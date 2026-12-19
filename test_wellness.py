import unittest
from wellness import assess,summarize
class Tests(unittest.TestCase):
 def test_allergy(self): self.assertEqual(assess({'avoid':'peanut'},'rice, peanut oil')['status'],'Avoid / review')
 def test_dialysis(self): self.assertEqual(assess({'condition':'dialysis'},'rice')['status'],'Clinician review')
 def test_empty(self): self.assertIsNone(summarize([])['sleep_hours'])
 def test_average(self): self.assertEqual(summarize([{'sleep':6,'tea':2},{'sleep':8,'tea':4}])['sleep_hours'],7)
if __name__=='__main__':unittest.main()
