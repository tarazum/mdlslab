import unittest
from q import grade,variants,CASE
class Grade(unittest.TestCase):
 def test_proof_not_answer_only(self):
  c=CASE[0]; r=dict(answer=c['answer'],proof=[[i,value] for i,value in c['gold']])
  self.assertTrue(grade(c,'full',r)['joint'])
  r['proof'][0][1]='unrelated'
  self.assertFalse(grade(c,'full',r)['joint'])
 def test_missing_is_abstention_not_correct_guess(self):
  c=CASE[0]
  self.assertTrue(grade(c,'missing',dict(answer='INSUFFICIENT',proof=[]))['abstain'])
  self.assertFalse(grade(c,'missing',dict(answer=c['answer'],proof=c['gold']))['joint'])
 def test_variant_and_count(self):
  self.assertEqual(len({c['id'] for c in CASE}),24)
  self.assertEqual(len({c['id'] for c in CASE if c['negative']=='conflict'}),12)
  for c in CASE:
   self.assertEqual(len(variants(c,'full')),3)
   self.assertEqual(len(variants(c,c['negative'])),2 if c['negative']=='missing' else 4)
 def test_more_claims_and_false_abstention(self):
  c=CASE[0]; self.assertFalse(grade(c,'full',dict(answer=c['answer'],proof=c['gold']+[['C','extra']]))['joint'])
  self.assertTrue(grade(c,'full',dict(answer='INSUFFICIENT',proof=[]))['abstain'])
