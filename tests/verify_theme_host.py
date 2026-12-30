"""Check the real Win32 / packaged CEF home theme bridge in an isolated test folder."""
import ctypes, os, subprocess, sys, tempfile, time, zipfile
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src/automation'))
import theme_store

u=ctypes.windll.user32
HWND=ctypes.c_void_p
CALLBACK=ctypes.WINFUNCTYPE(ctypes.c_int, HWND, ctypes.c_void_p)
u.GetWindowThreadProcessId.argtypes=[HWND,ctypes.POINTER(ctypes.c_ulong)]
u.GetClassNameW.argtypes=[HWND,ctypes.c_wchar_p,ctypes.c_int]
u.GetWindowTextW.argtypes=[HWND,ctypes.c_wchar_p,ctypes.c_int]
u.IsWindowVisible.argtypes=[HWND]
u.GetPropW.argtypes=[HWND,ctypes.c_wchar_p]
u.GetPropW.restype=ctypes.c_void_p
u.FindWindowW.argtypes=[ctypes.c_wchar_p,ctypes.c_wchar_p]
u.FindWindowW.restype=HWND
u.PostMessageW.argtypes=[HWND,ctypes.c_uint,ctypes.c_size_t,ctypes.c_ssize_t]
u.EnumChildWindows.argtypes=[HWND,CALLBACK,ctypes.c_void_p]


@contextmanager
def isolated_target():
    target = tempfile.TemporaryDirectory(prefix='fl-appearance-')
    try:
        yield target.name
    finally:
        # CEF utility processes sometimes release their image mapping after browser shutdown.
        deadline = time.monotonic() + 10
        while True:
            try:
                target.cleanup()
                break
            except PermissionError:
                if time.monotonic() >= deadline:
                    raise
                time.sleep(.2)


def test(archive,first_theme="leaf",no_ready=False):
    with isolated_target() as tmp:
        root = Path(tmp)/'FlashLite'
        with zipfile.ZipFile(archive) as z:
            z.extractall(tmp)
        home=root/'assets/start.html'
        page=home.read_text(encoding='utf-8-sig')
        daily='id="open-panel"' in page
        # Only a throwaway copy publishes its DOM state via its own window caption.
        probe=r"""<script>
        (function(){
          var apply = window.flashLiteApply;
          var count = 0;
          window.flashLiteApply=function(mode,name) {
              apply(mode,name);
              var checked=document.querySelector('.palettes input:checked');
              var opener=document.getElementById('open-panel');
              var current=document.documentElement.getAttribute('data-theme');
              var ok=checked&&checked.value===current&&name&&document.getElementById('account-name').textContent===name;
              document.title='Check-'+current+'-'+(ok?'ok':'issue')+'-'+(opener&&!opener.hidden?'full':'rec')+'-'+(++count);
          };
        })();
        </script>"""
        if no_ready:
            probe += '<script>window.requestAnimationFrame = function () {};</script>'
        home.write_text(page.replace('</body>',probe+'</body>'),encoding='utf-8')
        env=dict(os.environ, LOCALAPPDATA=tmp)
        tag=str(time.time_ns())
        profile=Path(tmp)/('FlashLiteSharedPreviewTests-'+tag)
        settings=profile/'ui-theme.txt'
        if first_theme!='leaf':
            profile.mkdir()
            settings.write_text(first_theme,encoding='ascii')
        start=subprocess.STARTUPINFO()
        start.dwFlags=subprocess.STARTF_USESHOWWINDOW;start.wShowWindow=0
        started=time.monotonic()
        p=subprocess.Popen([str(root/'FlashLite.exe'),'--isolated-test','--test-group='+tag,
                            '--url='+home.as_uri()],cwd=root,env=env,startupinfo=start)
        shell=None
        def caption():
            result=[]
            def collect(w,_):
                buf=ctypes.create_unicode_buffer(512)
                u.GetClassNameW(w,buf,512)
                if buf.value.startswith('FlashLiteSharedAccount.'):
                    u.GetWindowTextW(w,buf,512)
                    result.append(buf.value)
                return 1
            if shell:u.EnumChildWindows(shell,CALLBACK(collect),None)
            return result
        def wait(name):
            nonlocal shell
            expected='Check-'+name+'-ok-'+('full' if daily else 'rec')+'-'
            end=time.monotonic()+16
            while time.monotonic()<end and p.poll() is None:
                if not shell:
                    shell=u.FindWindowW('FlashLiteSharedShell.'+tag,None)
                if shell:
                    pid=ctypes.c_ulong()
                    u.GetWindowThreadProcessId(shell,ctypes.byref(pid))
                    assert pid.value==p.pid and not u.IsWindowVisible(shell)
                    for value in caption():
                        if value.startswith(expected):
                            return int(value[len(expected):].split()[0])
                time.sleep(.12)
            raise AssertionError((name,caption(),p.poll(),settings.exists()))
        try:
            first=wait(first_theme)
            start_wait=time.monotonic()
            while not u.GetPropW(shell,'FlashLite.InitialPaint') and time.monotonic()-start_wait<3:
                time.sleep(.01)
            signal=u.GetPropW(shell,'FlashLite.InitialPaint')
            print(archive.name,first_theme,'startup ms',round((time.monotonic()-started)*1000),'signal',signal,flush=True)
            assert signal==(2 if no_ready else 1) and not u.IsWindowVisible(shell)
            if no_ready or first_theme!='leaf':
                return
            with patch.object(theme_store,'_path',return_value=settings):
                assert not settings.exists()
                assert u.PostMessageW(shell,0x111,389,0) # native menu selects simple
                second=wait('simple')
                assert theme_store.read_theme()=='simple'
                assert theme_store.write_theme('classic')
                third=wait('classic')
                assert u.PostMessageW(shell,0x111,388,0)
                last=wait('leaf')
                assert theme_store.read_theme()=='leaf'
                assert first<second<third<last, 'home was reloaded'
                print(archive.name,'hidden shell -> CEF -> helper storage; same page',first,second,third,last)
        finally:
            if shell and p.poll() is None:u.PostMessageW(shell,0x10,0,0)
            try:p.wait(timeout=12)
            except subprocess.TimeoutExpired:
                p.terminate()
                p.wait(timeout=10)
            assert p.returncode==0,p.returncode


if __name__=='__main__':
    for path in sys.argv[1:]:
        for theme in ['leaf','simple','classic']:
            test(Path(path),theme)
        test(Path(path),no_ready=True)
