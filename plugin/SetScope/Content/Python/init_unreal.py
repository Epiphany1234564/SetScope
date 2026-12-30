"""Only install UI in a Windows editor process, never in a cook or Python commandlet."""
import sys
import unreal as ue


def _start_setscope():
    args = ue.SystemLibrary.get_command_line().lower()
    if sys.platform != "win32" or "-run=" in args or "-game" in args.split():
        return
    from setscope.plugin import install
    install()


_start_setscope()
