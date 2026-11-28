import unittest
from web_runtime import Model,Field


class RuntimeTests(unittest.TestCase):
    def test_bounds_types_and_required(self):
        class Data(Model):
            name:str=Field(min_length=1,max_length=5)
            value:float|None=Field(default=None,ge=0,le=100)
        self.assertEqual(Data(name='ok').model_dump(),{'name':'ok','value':None})
        for values in ({},{'name':''},{'name':'toolong'},{'name':'ok','value':True},{'name':'ok','value':float('nan')},{'name':'ok','value':101}):
            with self.assertRaises(ValueError):Data(**values)
