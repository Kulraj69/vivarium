import csv
import io
import json
import subprocess
from pathlib import Path
import tempfile
import unittest
from zipfile import ZipFile

from normalize import lobster, fixture


class TestReplay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory()
        cls.exe=Path(cls.temp.name)/'replay'
        subprocess.run(['g++','-std=c++17','-O3','-Wall','-Wextra','-Werror',
                        str(Path(__file__).with_name('replay.cpp')),'-o',str(cls.exe)],check=True)

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def invoke(self,rows,*flags):
        return subprocess.run([self.exe,*flags],input=rows,text=True,capture_output=True)

    def test_decimals_and_features(self):
        path=Path(self.temp.name)/'test.zip'
        with ZipFile(path,'w') as z:
            z.writestr('A_message_1.csv','34200.000000001,1,1,100,10000,1\n')
            z.writestr('A_orderbook_1.csv','10200,100,10000,300\n')
        quote=next(lobster(path))
        self.assertEqual(quote,(1,34200000000001,10000,300,10200,100))
        p=self.invoke(','.join(map(str,quote)))
        self.assertEqual(p.returncode,0)
        row=next(csv.DictReader(io.StringIO(p.stdout)))
        self.assertEqual([float(row[k]) for k in ('spread_e4','mid_e4','imbalance','micro_e4')],[200,10100,.5,10150])

    def test_bad_rows(self):
        for row in ['1,2,3,1,4,1','3,3,1,1,3,1','2,1,1,1,3,1','2,3,2,1,2,1','2,3,5,1,3,1',
                    '2,3,1,0,3,1','2,3,1,1,3,1,','2,3,1,1,3,x']:
            self.assertNotEqual(self.invoke('1,2,3,1,4,1\n'+row).returncode,0,row)

    def test_benchmark(self):
        p=self.invoke('\n'.join(','.join(map(str,r)) for r in fixture(2000)),'--bench')
        result=json.loads(p.stdout)
        self.assertEqual(result['events'],2000)
        self.assertLessEqual(result['p50_ns'],result['p99_ns'])
