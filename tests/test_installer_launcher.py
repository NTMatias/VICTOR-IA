"""Windows launcher tests in a temporary directory, without real accounts."""
import os
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
import time
import unittest

ROOT=Path(__file__).resolve().parents[1]
CSC=Path('C:/Windows/Microsoft.NET/Framework64/v4.0.30319/csc.exe')


@unittest.skipUnless(os.name=='nt' and CSC.exists(),'Windows C# compiler required')
class InstallerLauncher(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        build=(ROOT/'build').resolve();build.mkdir(exist_ok=True)
        cls.temp=tempfile.TemporaryDirectory(prefix='launcher-test-',dir=build)
        cls.folder=Path(cls.temp.name).resolve()
        assert build in cls.folder.parents
        cls.launcher=cls.folder/'VICTOR.IA.exe'
        subprocess.run([str(CSC),'/nologo','/target:winexe','/platform:x64',
            '/reference:System.Windows.Forms.dll','/win32manifest:'+str(ROOT/'tools/installer/launcher.manifest'),
            '/out:'+str(cls.launcher),str(ROOT/'tools/installer/Launcher.cs')],check=True,capture_output=True)
        source=cls.folder/'FakeEngine.cs'
        source.write_text('using System; using System.IO; class FakeEngine { static void Main() { File.WriteAllLines("engine-test.txt", new string[] {Environment.CurrentDirectory, Environment.GetEnvironmentVariable("WEBVIEW2_BROWSER_EXECUTABLE_FOLDER"), Environment.GetEnvironmentVariable("PYTHONIOENCODING")}); }}')
        subprocess.run([str(CSC),'/nologo','/target:winexe','/out:'+str(cls.folder/'victor-desktop.exe'),str(source)],check=True,capture_output=True)
        for relative in ('python/python.exe','desktop_backend.py','runtime/webview2/msedgewebview2.exe'):
            path=cls.folder/relative;path.parent.mkdir(parents=True,exist_ok=True);path.touch()
    @classmethod
    def tearDownClass(cls):cls.temp.cleanup()
    def test_binary_is_graphical_without_console(self):
        data=self.launcher.read_bytes();pe=struct.unpack_from('<I',data,0x3c)[0]
        self.assertEqual(struct.unpack_from('<H',data,pe+24+68)[0],2)
    def test_verify_rejects_missing_components_without_dialog(self):
        component=self.folder/'python/python.exe';component.unlink()
        try:self.assertEqual(subprocess.run([str(self.launcher),'--verify-install'],timeout=10).returncode,1)
        finally:component.touch()
        self.assertEqual(subprocess.run([str(self.launcher),'--verify-install'],timeout=10).returncode,0)
    def test_start_sets_bundled_browser_and_working_directory(self):
        self.assertEqual(subprocess.run([str(self.launcher)],cwd=ROOT,timeout=10).returncode,0)
        result=self.folder/'engine-test.txt';end=time.monotonic()+5
        while not result.exists() and time.monotonic()<end:time.sleep(.02)
        lines=result.read_text().splitlines()
        self.assertEqual(Path(lines[0]),self.folder)
        self.assertEqual(Path(lines[1]),self.folder/'runtime/webview2')
        self.assertEqual(lines[2],'utf-8')
