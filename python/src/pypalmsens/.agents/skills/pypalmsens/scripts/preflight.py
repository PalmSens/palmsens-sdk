"""Report whether this machine can run PyPalmSens.

Usage:
    python preflight.py            # human readable
    python preflight.py --json     # machine readable

Nothing here touches the instrument: discovery is read-only. Exit code is 0 when the package imports
and 1 when it does not, so the script is usable as a setup gate in CI.
"""

from __future__ import annotations

import argparse
import contextlib
import importlib.util
import json
import os
import platform
import shutil
import subprocess
import sys
from typing import Any

Results = list[dict[str, str]]
MIN_PYTHON = (3, 11)
HINT_DOTNET = 'Install .NET Runtime 10.0+ when the error mentions coreclr or "dotnet root".'
HINT_DRIVER = (
    'On Linux: FTDI D2XX library or device permissions missing, not "no device attached".'
)
HINT_RETRY = 'Check the physical connection and drivers, then retry.'
OPTIONAL = {
    'pandas': 'dataset.to_dataframe()',
    'matplotlib': 'curve.plot() and fit plots',
    'packaging': 'pypalmsens.lablink',
    'xarray': 'pypalmsens.lablink data access',
    'zeroconf': 'pypalmsens.lablink discovery',
}


def report(results: Results, status: str, subject: str, detail: str, hint: str = '') -> None:
    results.append({'status': status, 'subject': subject, 'detail': detail, 'hint': hint})


def check_python(results: Results) -> None:
    version = '.'.join(str(part) for part in sys.version_info[:3])
    if sys.version_info >= MIN_PYTHON:
        report(results, 'ok', 'python', version)
    else:
        report(
            results,
            'fail',
            'python',
            version,
            f'PyPalmSens needs Python {".".join(map(str, MIN_PYTHON))}+',
        )


def check_package(results: Results) -> Any | None:
    try:
        import pypalmsens as ps
    except Exception as exc:  # noqa: BLE001 - any import failure is worth reporting verbatim
        message = f'{type(exc).__name__}: {exc}'
        hint = HINT_DOTNET
        if 'lablink' in message:
            hint = 'Install the extra: pip install "pypalmsens[lablink]"'
        report(results, 'fail', 'pypalmsens', message, hint)
        return None
    report(results, 'ok', 'pypalmsens', f'package {ps.__version__}, core {ps.__sdk_version__}')
    return ps


def check_dotnet(results: Results, package_loaded: bool) -> None:
    if package_loaded:
        report(results, 'ok', '.NET runtime', 'loaded by pypalmsens at import')
        return
    executable = shutil.which('dotnet')
    root = os.environ.get('DOTNET_ROOT', '')
    detail = f'dotnet={executable or "not on PATH"} DOTNET_ROOT={root or "unset"}'
    if executable:
        try:
            version = subprocess.run(
                [executable, '--version'],
                check=False,
                capture_output=True,
                text=True,
                timeout=15,
            ).stdout.strip()
            detail = f'dotnet {version} at {executable}'
        except Exception as exc:  # noqa: BLE001
            detail = f'{detail} ({type(exc).__name__} reading version)'
    report(
        results,
        'warn' if executable else 'fail',
        '.NET runtime',
        detail,
        'Install .NET Runtime 10.0+ (dotnet-runtime-10.0 on Linux).',
    )


def check_optional(results: Results) -> None:
    for name, purpose in OPTIONAL.items():
        if importlib.util.find_spec(name) is None:
            report(
                results, 'info', name, f'missing (needed for {purpose})', f'pip install {name}'
            )
        else:
            report(results, 'ok', name, 'installed')


def check_devices(results: Results, ps: Any) -> None:
    try:
        instruments = ps.discover()
    except Exception as exc:  # noqa: BLE001 - drivers commonly raise instead of returning []
        driver_problem = 'D2XX' in type(exc).__name__ or 'FT_' in str(exc)
        hint = HINT_DRIVER if driver_problem else HINT_RETRY
        first_line = str(exc).splitlines()[0][:160] if str(exc) else type(exc).__name__
        report(results, 'warn', 'devices', f'{type(exc).__name__}: {first_line}', hint)
        return
    names = ', '.join(instrument.name for instrument in instruments) or 'none'
    report(
        results,
        'ok' if instruments else 'info',
        'devices',
        names,
        '' if instruments else 'Nothing discovered (Bluetooth is not scanned by default).',
    )


def check_dialout(results: Results) -> None:
    """Report whether the current user may open serial ports. POSIX only, so failures are skipped."""
    with contextlib.suppress(Exception):
        import grp

        try:
            dialout_gid = grp.getgrnam('dialout').gr_gid
        except KeyError:
            report(results, 'info', 'serial permissions', 'no dialout group on this distro')
            return

        member = dialout_gid in os.getgroups()
        report(
            results,
            'ok' if member else 'warn',
            'serial permissions',
            f'dialout group {"in" if member else "not in"} current groups',
            '' if member else 'Add the user to the dialout group, then log out and back in.',
        )


def check_platform(results: Results) -> None:
    system = platform.system()
    if system == 'Linux':
        check_dialout(results)

        by_id = '/dev/serial/by-id'
        if os.path.isdir(by_id):
            devices = [
                name for name in os.listdir(by_id) if 'PalmSens' in name or 'EmStat' in name
            ]
            report(
                results,
                'info' if not devices else 'ok',
                'serial ports',
                ', '.join(devices) or 'no PalmSens device under /dev/serial/by-id',
            )

        ftdi = any(
            os.path.exists(path)
            for path in (
                '/usr/local/lib/libftd2xx.so',
                '/usr/lib/libftd2xx.so',
                '/usr/lib64/libftd2xx.so',
            )
        )
        report(
            results,
            'ok' if ftdi else 'info',
            'FTDI D2XX driver',
            'found' if ftdi else 'not in the usual lib directories',
            ''
            if ftdi
            else 'Only instruments listed as FTDI in the compatibility table need this.',
        )
    elif system == 'Windows':
        report(
            results,
            'info',
            'drivers',
            'install PSTrace/MultiTrace or the PalmSens driver installer for FTDI instruments',
        )
    elif system == 'Darwin':
        report(results, 'info', 'drivers', 'FTDI instruments need the D2XX driver on macOS too')


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--json', action='store_true', help='print results as JSON')
    args = parser.parse_args()

    results: Results = []
    check_python(results)
    ps = check_package(results)
    check_dotnet(results, ps is not None)
    if ps is not None:
        check_devices(results, ps)
    check_optional(results)
    check_platform(results)

    if args.json:
        print(
            json.dumps(
                {'python': sys.version, 'system': platform.system(), 'checks': results},
                indent=2,
            )
        )
    else:
        icons = {'ok': 'ok  ', 'warn': 'warn', 'fail': 'FAIL', 'info': 'info'}
        print(f'PyPalmSens preflight on {platform.system()} ({platform.machine()})')
        for item in results:
            line = f'{icons[item["status"]]}  {item["subject"]}: {item["detail"]}'
            if item['hint']:
                line += f'\n       -> {item["hint"]}'
            print(line)

    return 1 if any(item['status'] == 'fail' for item in results) else 0


if __name__ == '__main__':
    sys.exit(main())
