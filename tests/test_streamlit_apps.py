"""Streamlit script/UI smoke tests, using its official in-process AppTest facility."""
import unittest
from streamlit.testing.v1 import AppTest

class Apps(unittest.TestCase):
    def test_all_five(self):
        for entry in ("quantlabs_pro.py","equity_research_ai.py","macrolens.py","alphalab.py","riskengine.py"):
            with self.subTest(entry=entry):
                app=AppTest.from_file(entry,default_timeout=30).run()
                self.assertEqual(len(app.exception),0,[x.message for x in app.exception])
                self.assertEqual(len(app.error),0,[x.value for x in app.error])
                self.assertGreater(len(app.metric),0)
    def test_dcf_updates(self):
        app=AppTest.from_file("equity_research_ai.py",default_timeout=30).run()
        def metric(name):return next(x.value for x in app.metric if x.label==name)
        before=metric("Modeled equity / share")
        next(x for x in app.number_input if x.label=="WACC (%)").set_value(13.)
        app.run()
        self.assertEqual(len(app.exception),0)
        self.assertNotEqual(before,metric("Modeled equity / share"))
    def test_risk_methods(self):
        app=AppTest.from_file("riskengine.py",default_timeout=30).run()
        next(x for x in app.selectbox if x.label=="Simulation method").select("Parametric lognormal")
        app.run()
        self.assertEqual(len(app.exception),0)
        self.assertEqual(len(app.error),0)
        self.assertTrue(any(x.label=="Median final value" for x in app.metric))

if __name__=="__main__":
    unittest.main()
