"""PC speaker sound for Gorillas.py, played from the same PLAY music strings the original QBasic game used.

The original GORILLA.BAS made all its sounds with QBasic's PLAY statement, which reads a small music language:
    A to G     play a note. Add + or # for sharp, - for flat, then an optional length and dots, as in "E-8."
    N n        play note number n (1 to 84), or a rest when n is 0
    P n        a pause (rest) of length n
    L n        the default note length: 1 is a whole note, 4 a quarter note, 16 a sixteenth note, up to 64
    O n        the octave, 0 to 6. Octave 3 starts with middle C. > and < go up or down an octave
    T n        the tempo, in quarter notes per minute (32 to 255)
    MN ML MS   normal (each note sounds for 7/8 of its length), legato (the full length) or staccato (3/4)
    MF MB      foreground or background playing; see Speaker.play() for how this module handles them

Like QBasic, the tempo, octave, length and style carry over from one string to the next, so a string that doesn't
set the tempo plays at whatever tempo an earlier string set. The game plays its strings in the same order as the
original, so every sound gets the same tempo it had in 1991.

The PC speaker could only play square waves, so that is what this module makes, at the speaker's own pitches: the
speaker's timer divides 1,193,182 Hz by a whole number, so each note is slightly off a perfect pitch, just like
on the real hardware."""

import time
from array import array

import pygame

PIT_FREQUENCY = 1193182
"""The PC's timer chip runs at 1,193,182 Hz. The speaker plays that frequency divided by a whole number."""

BEEP_FREQUENCY = 800
BEEP_SECONDS = 0.25
"""QBasic's BEEP statement sounds the speaker at 800 Hz for a quarter of a second."""

NOTE_STEPS = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}
"""How many semitones each note letter is above C."""


def noteFrequency(noteNumber):
    """Returns the pitch in Hz of a PLAY note number (1 to 84). Note 46 is the A above middle C, which is 440 Hz.
    The result is rounded to a pitch the PC speaker can actually make."""
    perfect = 440.0 * 2 ** ((noteNumber - 46) / 12.0)
    return PIT_FREQUENCY / float(round(PIT_FREQUENCY / perfect))


class PlayState(object):
    """The settings that carry over between PLAY strings. These are QBasic's defaults."""
    def __init__(self):
        self.tempo = 120
        self.octave = 4
        self.length = 4
        self.style = 7 / 8.0 # MN: notes sound for 7/8 of their length

    def key(self):
        return (self.tempo, self.octave, self.length, self.style)


def parsePlay(music, state):
    """Reads a PLAY string and returns its notes as a list of (frequency, soundSeconds, silenceSeconds) tuples.
    A frequency of 0 is a rest. The state object is changed the same way QBasic's PLAY would change it."""
    music = music.upper().replace(' ', '')
    notes = []
    i = 0

    def readNumber(pos):
        # Returns the number that starts at pos (or None if there isn't one) and the position after it.
        start = pos
        while pos < len(music) and music[pos].isdigit():
            pos += 1
        return (int(music[start:pos]) if pos > start else None), pos

    def readDots(pos):
        dots = 0
        while pos < len(music) and music[pos] == '.':
            dots += 1
            pos += 1
        return 1.5 ** dots, pos

    def noteSeconds(length, dotFactor):
        # A whole note lasts four beats, and the tempo is in beats (quarter notes) per minute.
        return 240.0 / (state.tempo * length) * dotFactor

    while i < len(music):
        command = music[i]
        i += 1

        if command in NOTE_STEPS:
            step = NOTE_STEPS[command]
            if i < len(music) and music[i] in '+#':
                step += 1
                i += 1
            elif i < len(music) and music[i] == '-':
                step -= 1
                i += 1
            length, i = readNumber(i)
            dotFactor, i = readDots(i)
            seconds = noteSeconds(length or state.length, dotFactor)
            noteNumber = state.octave * 12 + step + 1
            notes.append((noteFrequency(noteNumber), seconds * state.style, seconds * (1 - state.style)))

        elif command in 'NP':
            number, i = readNumber(i)
            dotFactor, i = readDots(i)
            if command == 'N':
                seconds = noteSeconds(state.length, dotFactor)
                if number:
                    notes.append((noteFrequency(number), seconds * state.style, seconds * (1 - state.style)))
                else:
                    notes.append((0, 0, seconds)) # N0 is a rest
            else:
                notes.append((0, 0, noteSeconds(number or state.length, dotFactor)))

        elif command in 'LOT':
            number, i = readNumber(i)
            if number is not None:
                if command == 'L':
                    state.length = min(max(number, 1), 64)
                elif command == 'O':
                    state.octave = min(max(number, 0), 6)
                else:
                    state.tempo = min(max(number, 32), 255)

        elif command == '>':
            state.octave = min(state.octave + 1, 6)
        elif command == '<':
            state.octave = max(state.octave - 1, 0)

        elif command == 'M' and i < len(music):
            style = music[i]
            i += 1
            if style == 'N':
                state.style = 7 / 8.0
            elif style == 'L':
                state.style = 1.0
            elif style == 'S':
                state.style = 3 / 4.0
            # MF and MB are read and skipped: the game itself says when to wait for a sound to finish.

    return notes


class Speaker(object):
    """Plays PLAY strings and beeps through pygame's mixer, one sound at a time like a real PC speaker.

    If enabled is False, or the computer has no working audio, nothing is heard but every function still takes
    the same amount of time, so the animations keep the same pace with or without sound."""

    def __init__(self, enabled=True, volume=0.2):
        self.state = PlayState()
        self.cache = {}
        self.channel = None
        self.rate = 44100
        self.channels = 1
        self.amplitude = int(32767 * min(max(volume, 0.0), 1.0))

        if enabled and pygame.mixer.get_init():
            self.rate, size, self.channels = pygame.mixer.get_init()
            if size == -16: # the samples this module makes are signed 16-bit numbers
                self.channel = pygame.mixer.Channel(0)
                pygame.mixer.set_reserved(1) # keep channel 0 for the speaker

    def makeSound(self, notes):
        """Turns a list of (frequency, soundSeconds, silenceSeconds) notes into a pygame Sound of square waves."""
        samples = array('h')
        total = 0.0 # the exact time so far, in samples, so rounding never builds up over many notes

        def addLevel(level, sampleCount):
            samples.extend(array('h', [level] * self.channels) * sampleCount)

        for frequency, soundSeconds, silenceSeconds in notes:
            if frequency and soundSeconds:
                end = total + soundSeconds * self.rate
                halfPeriod = self.rate / (2.0 * frequency)
                high = True
                edge = total
                while edge < end:
                    nextEdge = min(edge + halfPeriod, end)
                    addLevel(self.amplitude if high else -self.amplitude, int(round(nextEdge)) - int(round(edge)))
                    high = not high
                    edge = nextEdge
                total = end
            if silenceSeconds:
                end = total + silenceSeconds * self.rate
                addLevel(0, int(round(end)) - int(round(total)))
                total = end

        return pygame.mixer.Sound(buffer=samples.tobytes() if hasattr(samples, 'tobytes') else samples.tostring())

    def play(self, music, wait=False, whileWaiting=None):
        """Plays a PLAY string and returns how many seconds it lasts.

        With wait=False the sound plays in the background while the game goes on, like QBasic's MB. If a sound is
        still playing, the new one starts when it ends, the way MB queued notes. With wait=True this returns only
        after the sound has finished, like QBasic's MF, so an animation can move in step with the music.
        whileWaiting is a function to call again and again during that wait, such as one that lets the player quit."""
        key = (music,) + self.state.key()
        if key not in self.cache:
            notes = parsePlay(music, self.state)
            seconds = sum(sound + silence for frequency, sound, silence in notes)
            self.cache[key] = (notes, seconds, self.state.key(), None)
        notes, seconds, stateAfter, sound = self.cache[key]
        self.state.tempo, self.state.octave, self.state.length, self.state.style = stateAfter

        if self.channel is None:
            if wait and whileWaiting is None:
                time.sleep(seconds)
            elif wait:
                endTime = time.time() + seconds
                while time.time() < endTime:
                    whileWaiting()
                    pygame.time.wait(5)
            return seconds

        if sound is None:
            sound = self.makeSound(notes)
            self.cache[key] = (notes, seconds, stateAfter, sound)

        if wait:
            self.waitUntilQuiet(whileWaiting)
            self.channel.play(sound)
            self.waitUntilQuiet(whileWaiting)
        elif self.channel.get_busy():
            self.channel.queue(sound)
        else:
            self.channel.play(sound)
        return seconds

    def beep(self):
        """QBasic's BEEP: 800 Hz for a quarter of a second. It doesn't make the game wait."""
        if self.channel is None:
            return
        key = ('BEEP',)
        if key not in self.cache:
            self.cache[key] = self.makeSound([(BEEP_FREQUENCY, BEEP_SECONDS, 0)])
        self.channel.play(self.cache[key])

    def waitUntilQuiet(self, whileWaiting=None):
        """Waits until the speaker has finished playing, including anything queued. See play() for whileWaiting."""
        while self.channel is not None and self.channel.get_busy():
            if whileWaiting is not None:
                whileWaiting()
            pygame.time.wait(5)
