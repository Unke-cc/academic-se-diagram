# -*- coding: utf-8 -*-
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'scripts'))
from render_se_diagrams import (
    get_rect_intersection,
    get_diamond_intersection,
    get_ellipse_intersection,
    generate_function_structure,
    generate_er_diagram
)

class TestRenderSEDiagrams(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = self._tmp.name

    def tearDown(self):
        self._tmp.cleanup()

    def test_intersections(self):
        p = get_rect_intersection(0, 0, 100, 50, 200, 0)
        self.assertAlmostEqual(p[0], 50.0)
        self.assertAlmostEqual(p[1], 0.0)

        p_up = get_rect_intersection(0, 0, 100, 50, 0, 100)
        self.assertAlmostEqual(p_up[0], 0.0)
        self.assertAlmostEqual(p_up[1], 25.0)

        p_d = get_diamond_intersection(0, 0, 40, 20, 100, 0)
        self.assertAlmostEqual(p_d[0], 40.0)
        self.assertAlmostEqual(p_d[1], 0.0)

    def test_generate_function_structure(self):
        mods = [
            ("模块A", ["子功能1", "子功能2"]),
            ("模块B", ["子功能3", "子功能4"])
        ]
        svg_out = os.path.join(self.tmp, 'test_gen_fs.svg')
        drawio_out = os.path.join(self.tmp, 'test_gen_fs.drawio')
        generate_function_structure("测试系统", mods, svg_out, drawio_out)
        self.assertTrue(os.path.exists(svg_out))
        self.assertTrue(os.path.exists(drawio_out))
        with open(svg_out, 'r', encoding='utf-8') as f:
            content = f.read()
        self.assertIn("测试系统", content)
        self.assertIn("模", content); self.assertIn("块", content)

    def test_generate_er_diagram(self):
        entities = {
            'e1': {'name': '实体1', 'cx': 200, 'cy': 200, 'w': 120, 'h': 50},
            'e2': {'name': '实体2', 'cx': 600, 'cy': 200, 'w': 120, 'h': 50}
        }
        relations = {
            'r1': {
                'name': '关联', 'cx': 400, 'cy': 200, 'rw': 40, 'rh': 25,
                'links': [{'entity': 'e1', 'card': '1'}, {'entity': 'e2', 'card': 'n'}]
            }
        }
        svg_out = os.path.join(self.tmp, 'test_gen_er.svg')
        drawio_out = os.path.join(self.tmp, 'test_gen_er.drawio')
        generate_er_diagram(entities, relations, svg_out, drawio_out)
        self.assertTrue(os.path.exists(svg_out))
        self.assertTrue(os.path.exists(drawio_out))
        with open(svg_out, 'r', encoding='utf-8') as f:
            content = f.read()
        self.assertIn("实体1", content)
        self.assertIn("关联", content)

if __name__ == '__main__':
    unittest.main()
