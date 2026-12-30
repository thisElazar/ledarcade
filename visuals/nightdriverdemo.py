"""
Night Driver Demo - AI Attract Mode
====================================
Night Driver plays itself with AI navigating the road at night.

AI Strategy:
- Stay on the road by tracking road edges/markers
- Steer toward the road's center, which swings sideways in a turn
- Ease off the gas in sharp turns
"""

from . import Visual, Display, Colors, GRID_SIZE
from arcade import InputState, GameState

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from games.nightdriver import NightDriver


class NightDriverDemo(Visual):
    name = "NITE DRIVER"
    description = "AI drives at night"
    category = "demos"

    def __init__(self, display: Display):
        super().__init__(display)

    def reset(self):
        self.time = 0.0
        self.game = NightDriver(self.display)
        self.game.reset()
        self.game.started = True  # skip course select menu
        self.restart_timer = 0.0
        self.decision_timer = 0.0
        self.decision_interval = 0.03  # Recalculate every 30ms for responsive steering
        self.ai_steer_left = False
        self.ai_steer_right = False
        self.ai_gas = True  # AI holds gas by default

    def handle_input(self, input_state):
        # Demo doesn't respond to input (auto-plays)
        return False

    def update(self, dt):
        self.time += dt

        # If game over, restart after a pause by pressing gas
        if self.game.state == GameState.GAME_OVER:
            self.restart_timer += dt
            if self.restart_timer > 3.0:
                self.game.reset()
                self.game.started = True
                self.restart_timer = 0.0
            return

        # If crashed but not yet game over, keep updating so crash_timer runs
        if self.game.crashed:
            self.game.update(InputState(), dt)
            return

        # Make AI decisions periodically
        self.decision_timer += dt
        if self.decision_timer >= self.decision_interval:
            self.decision_timer = 0.0
            self._decide_action()

        # Create input state with AI's chosen actions
        ai_input = InputState()
        if self.ai_steer_left:
            ai_input.left = True
        if self.ai_steer_right:
            ai_input.right = True
        if self.ai_gas:
            ai_input.action_l_held = True

        self.game.update(ai_input, dt)

    def draw(self):
        self.game.draw()

        # Overlay "DEMO" text (blinking)
        if int(self.time * 2) % 2 == 0:
            self.display.draw_text_small(46, 1, "DEMO", Colors.GRAY)

    def _decide_action(self):
        """AI decision-making for Night Driver.

        Hold a target spot on the road. The road itself swings in a turn, so
        everything is measured from the game's road center.
        """
        game = self.game

        self.ai_steer_left = False
        self.ai_steer_right = False

        player_x = game.player_x - game.road_center  # Offset from road center
        curve = game.curve
        speed = game.speed
        max_speed = game.max_speed

        # Gas control: let off gas in sharp curves, floor it on straights
        # Sharper curve + higher speed = more reason to coast
        curve_severity = abs(curve) * (speed / max_speed)
        self.ai_gas = curve_severity < 0.4

        # Check for oncoming traffic - emergency dodge if in danger zone
        oncoming_near = False
        for car in game.oncoming_cars:
            if car['z'] < 0.7 and car['z'] > -0.05:
                oncoming_near = True
                break

        # Emergency: oncoming car close and we're in their lane
        # Danger zone extends to x~0.14 for wide vehicles (semi trucks)
        if oncoming_near and player_x < 0.15:
            self.ai_steer_right = True
            return

        # Slight right bias to avoid oncoming traffic in left lane
        # Oncoming cars at x = -0.55 to -0.35, collision width ~0.35
        target_x = 0.2 if oncoming_near else 0.08

        # Steer toward the target spot
        desired_rate = (target_x - player_x) * 4.0

        # Dead zone to prevent oscillation when nearly centered
        if desired_rate > 0.15:
            self.ai_steer_right = True
        elif desired_rate < -0.15:
            self.ai_steer_left = True

        # Emergency override near road edges (crash at ±0.85)
        if player_x > 0.75:
            self.ai_steer_left = True
            self.ai_steer_right = False
        elif player_x < -0.75:
            self.ai_steer_right = True
            self.ai_steer_left = False
