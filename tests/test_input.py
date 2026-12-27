"""Typing: names, angles, velocities and the settings screen."""

import unittest
import pygame
from helper import g, GameTest, Quit, down, up, post, ENTER, BACKSPACE, ESCAPE


class TypingTest(GameTest):
    def test_overlapping_keys_keep_their_order(self):
        self.play([[down('4')], [down('5')], [up('5')], [up('4')], [down(*ENTER)]])
        self.assertEqual(self.ask(), '45')

    def test_capital_letter_when_shift_is_released_first(self):
        shift = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_LSHIFT, mod=0, unicode='')
        shiftUp = pygame.event.Event(pygame.KEYUP, key=pygame.K_LSHIFT, mod=0)
        self.play([[shift], [down('C')], [shiftUp], [up('c')], [down('a')], [down(*ENTER)]])
        self.assertEqual(self.ask(), 'Ca')

    def test_releasing_a_key_held_since_the_last_throw_types_nothing(self):
        self.play([[up('9')], [down('4')], [down('5')], [down(*ENTER)]])
        self.assertEqual(self.ask(), '45')

    def test_keys_after_enter_go_to_the_next_question(self):
        post(down('4'), down('5'), down(*ENTER), down('8'), down('0'), down(*ENTER))
        self.assertEqual(self.ask(), '45')
        self.assertEqual(self.ask(), '80')

    def test_letters_outside_the_english_keyboard(self):
        post(down(252, '\u00fc'), down(241, '\u00f1'), down(*ENTER))
        self.assertEqual(self.ask(), '\u00fc\u00f1')

    def test_french_top_row_digit(self):
        post(down(pygame.K_AMPERSAND, '1'), down(*ENTER)) # Shift and the & key type 1 on a French keyboard
        self.assertEqual(self.ask(allowed='0123456789'), '1')

    def test_number_pad_without_num_lock(self):
        post(down(pygame.K_KP4, ''), down(pygame.K_KP5, ''), down(*ENTER))
        self.assertEqual(self.ask(), '45')

    def test_backspace_before_the_question_is_first_drawn(self):
        post(down('4'), down(*BACKSPACE), down('7'), down(*ENTER))
        self.assertEqual(self.ask(), '7')

    def test_character_that_is_not_allowed_beeps(self):
        post(down('x'), down('4'), down(*ENTER))
        self.assertEqual(self.ask(allowed='0123456789'), '4')
        self.assertEqual(self.beeps, 1)

    def test_answering_no_to_the_quit_question_keeps_the_text(self):
        self.play([[down('4')], [down(*ESCAPE)], [up('4')], [down('n')], [down('5')], [down(*ENTER)]])
        self.assertEqual(self.ask(), '45')

    def test_answering_yes_to_the_quit_question_quits(self):
        self.play([[down(*ESCAPE)], [down('y')]])
        with self.assertRaises(Quit):
            self.ask()


class ThrowTest(GameTest):
    def shot(self, text):
        self.play([[down(*ENTER) if character == '\n' else down(character)] for character in text])
        return g.getShot(self.canvas, 'A', 'B', 1)

    def test_normal_throw(self):
        self.assertEqual(self.shot('45\n80\n'), (45, 80))

    def test_too_big_angle_and_velocity_are_asked_again(self):
        self.assertEqual(self.shot('945\n360\n580\n300\n'), (360, 300))
        self.assertEqual(self.beeps, 2)


class SettingsTest(GameTest):
    def gravity(self, text):
        # Enter gives the default for the opponent, both names, the wind and the points.
        self.play([[down(*ENTER) if character == '\n' else down(character)] for character in '\n' * 5 + text + 'p'])
        return g.showSettingsScreen(self.canvas)[3]

    def test_lowest_and_highest_gravity(self):
        self.assertEqual(self.gravity('0.1\n'), 0.1)
        self.assertEqual(self.gravity('100\n'), 100)
        self.assertEqual(self.beeps, 0)

    def test_gravity_outside_the_limits_is_asked_again(self):
        self.assertEqual(self.gravity('999999\n100.1\n0.05\n0\n9.8\n'), 9.8)
        self.assertEqual(self.beeps, 4)


if __name__ == '__main__':
    unittest.main()
