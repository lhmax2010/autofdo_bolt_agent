import math
import unittest

from afdo_wf.common import GateError
from afdo_wf.layout_inference import JointFit, launch_power, position_diagnostics


class LayoutInference(unittest.TestCase):
    def test_joint_model_recovers_arm_and_categorical_position(self):
        effects = {'A': 0, 'B': -0.13, 'C': 0.06}
        position = {0: 0, 1: 0.23, 2: -0.16}
        orders = ['ABC', 'BCA', 'CAB', 'CBA', 'ACB', 'BAC']
        blocks = [[(arm, i, math.exp(block/7 + effects[arm] + position[i]))
                   for i, arm in enumerate(order)] for block, order in enumerate(orders)]
        fit = JointFit(blocks)
        self.assertEqual(fit.df, 8)
        self.assertAlmostEqual(fit.positions[1], 0.23)
        self.assertAlmostEqual(fit.positions[2], -0.16)
        self.assertAlmostEqual(fit.contrast({'A': -1, 'B': 1})['estimate'], -0.13)
        gain = fit.contrast({'A': 0.2, 'B': 0.8, 'C': -1})
        self.assertAlmostEqual(gain['estimate'], -0.164)
        self.assertAlmostEqual(gain['se'], 0)

    def test_joint_model_rejects_incomplete_or_confounded_blocks(self):
        ordered = [('A', 0, 1), ('B', 1, 2)]
        with self.assertRaisesRegex(GateError, 'not identifiable'):
            JointFit([ordered]*5)
        with self.assertRaisesRegex(GateError, 'incomplete'):
            JointFit([ordered, ordered[:1]])

    def test_paired_no_position_and_vif(self):
        rows = [('stratum', x, -0.03 + 0.2*x) for x in (1, 2, 3, 4)]
        result = position_diagnostics(rows)
        self.assertAlmostEqual(result['adjusted']['estimate'], -0.03)
        self.assertAlmostEqual(result['unadjusted']['estimate'], 0.47)
        self.assertAlmostEqual(result['slope'], 0.2)
        self.assertAlmostEqual(result['treatment_vif'], 6)
        self.assertEqual(result['position_histogram'], {1: 1, 2: 1, 3: 1, 4: 1})

    def test_power_uses_block_and_position_degrees_of_freedom(self):
        smaller = launch_power(24, 3, 0.028)
        larger = launch_power(56, 7, 0.028)
        self.assertEqual(smaller['df'], 44)
        self.assertEqual(larger['df'], 324)
        self.assertGreater(larger['superiority'], smaller['superiority'])
        self.assertGreater(larger['equivalence'], smaller['equivalence'])
