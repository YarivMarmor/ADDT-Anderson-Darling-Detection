from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).parent))
from streamlit_app import EXAMPLES, ROOT, parse_data, run_analysis, default_parameters, png
from streamlit.testing.v1 import AppTest

class TestWeb(unittest.TestCase):
    def test_reference_examples(self):
        for name,mode,peak,score in [("Measurement precision change",0,395,6.1353),("Normal-to-Uniform example",1,364,2.5913)]:
            raw=parse_data((ROOT/"examples"/EXAMPLES[name]).read_bytes())
            a,b=default_parameters(raw,mode)
            df,best,s=run_analysis(raw,mode,float(f"{a:.15g}"),float(f"{b:.15g}"),20)
            self.assertEqual(best,peak)
            self.assertAlmostEqual(s,score,places=4)
            self.assertTrue(png(df,best,20).startswith(b"\x89PNG"))
    def test_modes_and_validation(self):
        raw=parse_data(b"1\n2\n3\n4\n5\n6\n")
        for mode in range(3):
            a,b=default_parameters(raw,mode)
            df,best,s=run_analysis(raw,mode,a,b,2)
            self.assertEqual(len(df),6)
            self.assertIn(best,range(2,5))
        for bad in [b"1\n2\nnan",b"1\n2\nabc",b"1\n2",b"1\n"*2001]:
            with self.assertRaises(ValueError): parse_data(bad)
    def test_app(self):
        a=AppTest.from_file(str(Path(__file__).with_name("streamlit_app.py"))).run(timeout=30)
        self.assertFalse(a.exception)
        a.button[0].click().run(timeout=30)
        self.assertFalse(a.exception)
        self.assertEqual(a.metric[0].value,"395")
        a.selectbox[1].set_value("Uniform").run(timeout=30)
        self.assertFalse(a.exception)
        self.assertEqual(len(a.metric),0)
        a.checkbox[0].check().run(timeout=30)
        self.assertFalse(a.exception)
        a.button[0].click().run(timeout=30)
        self.assertFalse(a.exception)
        self.assertEqual(len(a.metric),2)

if __name__=="__main__": unittest.main()
