"""Windows service host for uwccd (pywin32).

  uwccd.exe                     started by the Service Control Manager
  uwccd.exe --startup auto install | remove | start | stop | restart    (pywin32 HandleCommandLine)
  uwccd.exe debug               run in the console (as administrator), Ctrl+C to stop
  uwccd.exe run [--mock]        same as `python -m uwccd` (console, no SCM)
"""
import logging
import logging.handlers
import os
import sys
import threading

import servicemanager
import win32event
import win32service
import win32serviceutil

SERVICE_NAME = "uwccd"
DISPLAY_NAME = "OUCC service"               # "UWCC Control Center service" before 1.8.2.6
DESCRIPTION = ("Performance modes, fan curves, keyboard lighting, battery protection and the Bluetooth liquid cooler "
               "for Uniwill/Tongfang laptops (open re-implementation of GCUService).")
STOP_TIMEOUT_S = 35


def setup_logging():
    from .winplat import data_root
    d = os.path.join(data_root(), "log")
    os.makedirs(d, exist_ok=True)
    h = logging.handlers.RotatingFileHandler(os.path.join(d, "uwccd.log"), maxBytes=2_000_000, backupCount=3, encoding="utf-8")
    h.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    root = logging.getLogger()
    root.handlers[:] = [h]
    root.setLevel(logging.INFO)


class UwccService(win32serviceutil.ServiceFramework):
    _svc_name_ = SERVICE_NAME
    _svc_display_name_ = DISPLAY_NAME
    _svc_description_ = DESCRIPTION

    def __init__(self, args):
        super().__init__(args)
        self.stop_event = win32event.CreateEvent(None, 0, 0, None)
        self.done = threading.Event()

    def SvcStop(self):
        if not self.done.is_set():
            self.done.set()
            deadline = threading.Timer(STOP_TIMEOUT_S, os._exit, args=(3,))
            deadline.daemon = True
            deadline.start()
            self.ReportServiceStatus(win32service.SERVICE_STOP_PENDING, waitHint=STOP_TIMEOUT_S * 1000)
            win32event.SetEvent(self.stop_event)

    def SvcShutdown(self):
        self.SvcStop()

    def SvcDoRun(self):
        setup_logging()
        log = logging.getLogger("uwccd")
        servicemanager.LogInfoMsg(f"{SERVICE_NAME} starting")
        try:
            from ..api import serve
            from ..service import Service
            svc = Service()
            svc.start()
            httpd = serve(svc, int(os.environ.get("UWCC_PORT", "47321")))
        except Exception as e:  # noqa: BLE001
            log.exception("start failed")
            servicemanager.LogErrorMsg(f"{SERVICE_NAME} failed to start: {e}")
            return
        if not self.done.is_set():
            self.ReportServiceStatus(win32service.SERVICE_RUNNING)
        win32event.WaitForSingleObject(self.stop_event, win32event.INFINITE)
        log.info("stopping")
        try:
            httpd.shutdown()
        except Exception:  # noqa: BLE001
            log.exception("HTTP shutdown")
        finally:
            httpd.server_close()
        try:
            svc.stop()
        except Exception:  # noqa: BLE001
            log.exception("stop")


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "run":
        sys.argv = [sys.argv[0]] + sys.argv[2:]
        from ..__main__ import main as console_main
        sys.exit(console_main())
    if len(sys.argv) == 1:
        # Keep ownership until process exit, even if SCM has already reported STOPPED.
        instance = win32event.CreateMutex(None, False, r"Global\OUCC-uwccd-service")
        result = win32event.WaitForSingleObject(instance, 0)
        if result not in (0, 0x80):  # WAIT_OBJECT_0 / WAIT_ABANDONED
            sys.exit(3)
        servicemanager.Initialize()
        servicemanager.PrepareToHostSingle(UwccService)
        servicemanager.StartServiceCtrlDispatcher()
        # Python's executor shutdown can otherwise keep the old process alive indefinitely.
        os._exit(0)
    else:
        win32serviceutil.HandleCommandLine(UwccService)


if __name__ == "__main__":
    main()
