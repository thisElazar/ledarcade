"""
LED Arcade Visuals Package
==========================
Collection of visual effects and animations for the 64x64 LED matrix.
These are non-interactive displays meant for ambiance, art, or demonstrations.
"""

from abc import ABC, abstractmethod
from typing import Tuple

# Import the display system from arcade
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from arcade import Display, Colors, GRID_SIZE


class Visual(ABC):
    """Base class for all visual effects."""

    name: str = "Unnamed Visual"
    description: str = ""

    def __init__(self, display: Display):
        self.display = display
        self.time = 0.0  # Total elapsed time
        self.wants_exit = False  # Set True to return to menu
        self.reset()

    @abstractmethod
    def reset(self):
        """Reset the visual to initial state."""
        pass

    @abstractmethod
    def update(self, dt: float):
        """Update visual state. dt is delta time in seconds."""
        self.time += dt

    @abstractmethod
    def draw(self):
        """Draw the visual to the display."""
        pass

    def handle_input(self, input_state) -> bool:
        """
        Optional: Handle input for interactive visuals.
        Return True if input was consumed, False otherwise.
        Default implementation does nothing.
        """
        return False

    # Shared controls: every visual steps, repeats, stops and labels alike.
    REPEAT_AFTER = 12       # frames held before it repeats (0.4 s)
    REPEAT_EVERY = 4
    LABEL_FRAMES = 60       # how long a label stays (2 s)

    def pressed(self, input_state, direction):
        """True on a press, then repeatedly while the direction is held."""
        held = self.__dict__.setdefault('_held_frames', {})
        if not getattr(input_state, direction):
            held[direction] = 0
            return False
        n = 0 if getattr(input_state, direction + '_pressed') else held.get(direction, 0)
        held[direction] = n + 1
        return n == 0 or (n >= self.REPEAT_AFTER and n % self.REPEAT_EVERY == 0)

    def speed_input(self, input_state, attr, step, low, high, base=1.0):
        """Left/Right changes self.<attr> a step at a time, stopping at the
        ends, and shows it; `base` is the value shown as 1X. Returns True if
        it used the input. Pair with draw_label()."""
        right, left = self.pressed(input_state, 'right'), self.pressed(input_state, 'left')
        if right or left:
            value = (round(getattr(self, attr) / step) + (1 if right else -1)) * step
            value = round(max(low, min(high, value)), 4)
            setattr(self, attr, value)
            self.show_label(f"SPEED {round(value / base, 2):g}X")
        return bool(input_state.left or input_state.right)

    def show_label(self, text):
        """Put a short label top left for two seconds. Pair with draw_label()."""
        self._label_text, self._label_frames = text, self.LABEL_FRAMES

    def draw_label(self):
        """Call last in draw()."""
        frames = getattr(self, '_label_frames', 0)
        if frames <= 0:
            return
        self._label_frames = frames - 1
        self.display.draw_rect(0, 0, 4 * len(self._label_text) + 3, 9, Colors.BLACK)
        self.display.draw_text_small(2, 2, self._label_text, Colors.WHITE)

    def close(self):
        """Optional: release what reset() acquired (DOOM's attract mode runs an
        engine process). The shells and slideshows call it when they drop a visual."""
        pass

    def _draw_loading(self, progress, label=""):
        """Draw a universal loading screen with green progress bar.

        Args:
            progress: 0.0 to 1.0 fill amount
            label: optional text shown below the title (e.g. "HEROES")
        """
        self.display.clear()
        self.display.draw_text_small(2, 20, self.name, (200, 160, 40))
        if label:
            self.display.draw_text_small(2, 28, label, (180, 180, 180))
        bar_x, bar_y, bar_w, bar_h = 4, 38, 56, 6
        self.display.draw_rect(bar_x, bar_y, bar_w, bar_h, (80, 80, 80),
                               filled=False)
        fill_w = int((bar_w - 2) * max(0.0, min(1.0, progress)))
        if fill_w > 0:
            self.display.draw_rect(bar_x + 1, bar_y + 1, fill_w, bar_h - 2,
                                   (0, 200, 0))


# Import all visuals
from .plasma import Plasma
from .starfield import Starfield
from .fire import Fire
from .matrix import Matrix
from .life import Life
from .lifelab import LifeLab
from .clock import Clock
from .weather import Weather
from .dvd import DVD
from .lava import Lava
from .slime import Slime
from .slimelab import SlimeLab
from .solitaire import Solitaire
from .polaroid import Polaroid
from .road import Road
from .bml import BML
from .highway import Highway
from .intersection import Intersection
from .roundabout import Roundabout
from .interchange import Interchange
from .greenwave import GreenWave
from .painting import PAINTING_VISUALS
from .plates import Haeckel, Audubon, Merian, Redoute, Gould
from .mobius import Mobius
from .lake import Lake
from .quarks import Quarks
from .hodge import Hodge
from .faders import Faders
from .ripples import Ripples
from .aurora import Aurora
from .gyre import Gyre
from .rug import Rug
from .trance import Trance
from .wolfram import Wolfram
from .mitosis import Mitosis
from .mitosislab import MitosisLab
from .balloons import Balloons
from .boids import Boids
from .boidslab import BoidsLab
from .attractors import Attractors
from .flux import Flux
from .cat import Cat
from .aquarium import Aquarium
from .xorpattern import XORPattern
from .twister import Twister
from .rotozoom import Rotozoom
from .rainbow import Rainbow
from .moire import Moire
from .cylon import Cylon
from .sinescroller import SineScroller
from .copperbars import CopperBars
from .gallery3d import (GalleryArt, GallerySprites, GalleryAutomata,
                        GalleryScience, GalleryDigital, GalleryEffects,
                        GallerySalon, GalleryMuseum,
                        GalleryArt as Gallery3D)
from .win95maze import Win95Maze
from .cyclic import Cyclic
from .particlelife import ParticleLife
from .particlelifelab import ParticleLifeLab
from .fireflies import Fireflies
from .starwarsca import StarWarsCA
from .truchet import Truchet
from .sandpile import Sandpile
from .percolation import Percolation
from .settings import Settings
from .safety import Safety
from .mirror import Mirror
from .gamma import Gamma
from .timers import Timers
from .effects import Effects
from .testpattern import TestPattern
from .about import About
from .sysinfo import SysInfo
from .credits import Credits
from .stats import Stats
from .controls import Controls
from .shutdown import Shutdown
from .usb_share import UsbShare
from .wifi_config import WiFiConfig
from .refresh import Refresh
from .idlemix import IdleMix
from .paint import Paint
from .paint_gif import PaintGif
from .newtoncradle import NewtonCradle
from .dblpendulum import DblPendulum
from .orbits import OrbitsSolar, OrbitsMulti
from .emfield import Coulomb
from .wavetank import WaveTank
from .optics import Optics
from .radioactive import Radioactive
from .turing import TuringPatterns
from .grayscott import GrayScott
from .hodgelab import HodgeLab
from .ruglab import RugLab
from .cycliclab import CyclicLab
from .quarkslab import QuarksLab
from .lenia import Lenia, LeniaLab
from .neurons import Neurons
from .fluid import FluidTunnel, FluidInk, FluidMixing, FluidPlay, FluidSculpt
from .globe import Earth
from .molecule import Molecule
from .orbitals import Orbitals
from .electrons import Electrons
from .lattice import Lattice
from .proteins import Proteins
from .peptides import Peptides
from .periodic import Periodic
from .microscope import Microscope
from .cell import Cell
from .dna import DNA
from .spectroscope import Spectroscope
from .oscilloscope import Oscilloscope
from .chladni import Chladni
from .theremin import Theremin
from .metronome import Metronome
from .turntable import Turntable
from .drummachine import DrumMachine
from .synthesizer import Synthesizer
from .chordchart import ChordChart
from .rudiments import DrumRudiments
from .latindna import LatinDNA
from .latingrooves import LatinGrooves
from .sauces import Sauces
from .flavors import Flavors
from .baking import Baking
from .pantry import Pantry
from .pasta import Pasta
from .spices import Spices
from .knife import Knife
from .knots import Knots
from .colortheory import ColorTheory
from .butcher import Butcher
from .scales import Scales
from .circle5ths import CircleOfFifths
from .clouds import Clouds
from .watchgears import WatchGears
from .camshaft import Camshaft
from .grandfather import GrandfatherClock
from .locomotive import Locomotive
from .modelt import ModelT
from .beamengine import BeamEngine
from .singer import Singer
from .projector import Projector
from .typewriter import Typewriter
from .musicbox import MusicBox
from .pianoroll import PianoRoll
from .gutenberg import GutenbergPress
from .orrery import Orrery
from .gyroscope import Gyroscope
from .curta import Curta
from .jacquard import Jacquard
from .gramophone import Gramophone
from .hurdygurdy import HurdyGurdy
from .antikythera import Antikythera
from .astrolabe import Astrolabe
from .archimedes import Archimedes
from .frozen_lake import FrozenLake
from .crystallize import Crystallize
from .drift3d import Drift3D
from .testament import Testament
from .wondercabinet import (WonderGlow, WonderMarquee, WonderCrawl,
                            WonderSlide, WonderDrop, WonderSpin,
                            WonderPacMan, WonderInvaders, WonderTetris,
                            WonderMatrix, WonderNeon, WonderFilm,
                            WonderRetroTV, WonderDK, WonderFrogger,
                            WonderLife, WonderHodge, WonderStarWars,
                            WonderBoids, WonderSlime, WonderDiffusion,
                            WonderBrain, WonderFlow, WonderSand,
                            WonderSauron, WonderPong, WonderSega, WonderPS1,
                            WonderInsertCoin, WonderCreeper, WonderNyanCat,
                            WonderC64, WonderGameBoy, WonderDOS,
                            WonderBSOD, WonderLoading, WonderColorBars,
                            WonderVHS, WonderBoing,
                            WonderNES, WonderN64, WonderAtari,
                            WonderBreakout, WonderSnake, WonderAsteroids,
                            WonderDoom, WonderPipe, WonderWinXP,
                            WonderGlitch, WonderTypewriter, WonderZoom,
                            WonderVinyl, WonderCassette,
                            WonderVertigo, WonderStargate, WonderPsycho,
                            WonderJaws,
                            WonderET, WonderAlien, WonderExorcist,
                            WonderGodzilla,
                            WonderBladeRunner, WonderCloseEncounters,
                            WonderTron, WonderJurassicPark,
                            WonderIndiana, WonderMetropolis,
                            WonderKingKong, WonderWizardOz,
                            WonderGhostbusters)
from .agariodemo import AgarioDemo
from .arkanoid_demo import ArkanoidDemo
from .bloonsdemo import BloonsDemo
from .bloonstddemo import BloonsTDDemo
from .asteroidsdemo import AsteroidsDemo
from .bombermandemo import BombermanDemo
from .bowlingdemo import BowlingDemo
from .breakoutdemo import BreakoutDemo
from .burgertimedemo import BurgerTimeDemo
from .centipededemo import CentipedeDemo
from .checkersdemo import CheckersDemo
from .chessdemo import ChessDemo
from .connect4demo import Connect4Demo
from .dartsdemo import DartsDemo
from .defenderdemo import DefenderDemo
from .digdugdemo import DigDugDemo
from .donkeykongdemo import DonkeyKongDemo
from .flappydemo import FlappyDemo
from .froggerdemo import FroggerDemo
from .galagademo import GalagaDemo
from .game2048demo import Game2048Demo
from .geometrydemo import GeometryDemo
from .indy500demo import Indy500Demo
from .invadersdemo import InvadersDemo
from .jezzballdemo import JezzBallDemo
from .lightsoutdemo import LightsOutDemo
from .loderunnerdemo import LodeRunnerDemo
from .lunarlanderdemo import LunarLanderDemo
from .mancalademo import MancalaDemo
from .monstermazedemo import MonsterMazeDemo
from .mspacmandemo import MsPacManDemo
from .nightdriverdemo import NightDriverDemo
from .othellodemo import OthelloDemo
from .pacmandemo import PacManDemo
from .pinballdemo import PinballDemo
from .pipedreamdemo import PipeDreamDemo
from .pooldemo import PoolDemo
from .pongdemo import PongDemo
from .doomdemo import DoomDemo
from .qbertdemo import QBertDemo
from .shuffleboarddemo import ShuffleboardDemo
from .skifreedemo import SkiFreeDemo
from .snakedemo import SnakeDemo
from .spacecruisedemo import SpaceCruiseDemo
from .stackdemo import StackDemo
from .stickrunnerdemo import StickRunnerDemo
from .tetrisdemo import TetrisDemo
from .trashblasterdemo import TrashBlasterDemo
from .moon import MoonPhases
from .constellations import Constellations
from .fractals import Fractals
from .primes import Primes
from .fibonacci import Fibonacci
from .pi import Pi
from .solids import Solids
from .tessellations import Tessellations
from .spirograph import Spirograph
from .watercycle import WaterCycle
from .coins import Coins
from .flags import Flags
from .knitting import Knitting
from .language import Language
from .pottery import Pottery
from .scripts import Scripts
from .weaving import Weaving
from .signs import Signs
from .matter import MatterPhases
# epidemic.py removed
from .walk import Walk
from .yoga import Yoga
from .sorting import Sorting
from .predprey import PredPrey
from .turingmachine import TuringMachine
from .evolution import Evolution
from .gametheory import GameTheory
from .erosion import Erosion
from .atlas import Atlas
# globe.py class renamed to Earth (old GIF-based earth.py deleted)
from .convection import Convection
from .entropy import Entropy
from .maxwell import MaxwellDemon
from .network import Network
from .seismic import Seismic
from .tectonic import Tectonic
from .ecosystem import Ecosystem
from .slideshow import (
    Slideshow, AllVisuals, Chill, Energy, ArtGallery,
    Demoscene, Complexity,
    ScienceLab, Title, Demos, MusicMix, Customs, Education,
    Naturalist,
)

# List of all available visuals
ALL_VISUALS = [
    Plasma,
    Starfield,
    Fire,
    Matrix,
    Life,
    LifeLab,
    Clock,
    Weather,
    DVD,
    Lava,
    Slime,
    SlimeLab,
    Solitaire,
    Polaroid,
    Road,
    Mobius,
    Lake,
    Quarks,
    QuarksLab,
    Hodge,
    Faders,
    Ripples,
    Aurora,
    Gyre,
    Rug,
    Trance,
    Wolfram,
    Mitosis,
    MitosisLab,
    Balloons,
    Boids,
    BoidsLab,
    Attractors,
    Flux,
    FrozenLake,
    Crystallize,
    Cat,
    Aquarium,
    XORPattern,
    Twister,
    Rotozoom,
    Rainbow,
    Moire,
    Cylon,
    SineScroller,
    CopperBars,
    GalleryArt,
    GallerySprites,
    GalleryAutomata,
    GalleryScience,
    GalleryDigital,
    GalleryEffects,
    GallerySalon,
    GalleryMuseum,
    *PAINTING_VISUALS,
    Haeckel,
    Audubon,
    Merian,
    Redoute,
    Gould,
    Win95Maze,
    Cyclic,
    ParticleLife,
    Fireflies,
    StarWarsCA,
    Truchet,
    Sandpile,
    Percolation,
    Settings,
    Safety,
    Mirror,
    Gamma,
    Timers,
    Effects,
    TestPattern,
    About,
    SysInfo,
    Credits,
    Stats,
    Controls,
    Shutdown,
    UsbShare,
    WiFiConfig,
    Refresh,
    IdleMix,
    Paint,
    PaintGif,
    NewtonCradle,
    DblPendulum,
    OrbitsSolar,
    OrbitsMulti,
    Coulomb,
    WaveTank,
    Optics,
    Radioactive,
    TuringPatterns,
    GrayScott,
    HodgeLab,
    RugLab,
    CyclicLab,
    Lenia,
    LeniaLab,
    Neurons,
    FluidTunnel,
    FluidInk,
    FluidMixing,
    FluidPlay,
    FluidSculpt,
    Earth,
    Molecule,
    Orbitals,
    Electrons,
    Lattice,
    Proteins,
    Peptides,
    Periodic,
    Microscope,
    Cell,
    DNA,
    Spectroscope,
    Oscilloscope,
    Chladni,
    Theremin,
    Metronome,
    Turntable,
    DrumMachine,
    Synthesizer,
    ChordChart,
    DrumRudiments,
    LatinDNA,
    LatinGrooves,
    Sauces,
    Flavors,
    Baking,
    Pantry,
    Pasta,
    Spices,
    Knife,
    Knots,
    ColorTheory,
    Butcher,
    Scales,
    CircleOfFifths,
    Clouds,
    WatchGears,
    Camshaft,
    GrandfatherClock,
    Locomotive,
    ModelT,
    BeamEngine,
    Singer,
    Projector,
    Typewriter,
    MusicBox,
    PianoRoll,
    GutenbergPress,
    Orrery,
    Gyroscope,
    Curta,
    Jacquard,
    Gramophone,
    HurdyGurdy,
    Antikythera,
    Astrolabe,
    Archimedes,
    Drift3D,
    Testament,
    WonderGlow,
    WonderMarquee,
    WonderCrawl,
    WonderSlide,
    WonderDrop,
    WonderSpin,
    WonderPacMan,
    WonderInvaders,
    WonderTetris,
    WonderMatrix,
    WonderNeon,
    WonderFilm,
    WonderRetroTV,
    WonderDK,
    WonderFrogger,
    WonderLife,
    WonderHodge,
    WonderStarWars,
    WonderBoids,
    WonderSlime,
    WonderDiffusion,
    WonderBrain,
    WonderFlow,
    WonderSand,
    WonderSauron,
    WonderPong,
    WonderSega,
    WonderPS1,
    WonderInsertCoin,
    WonderCreeper,
    WonderNyanCat,
    WonderC64,
    WonderGameBoy,
    WonderDOS,
    WonderBSOD,
    WonderLoading,
    WonderColorBars,
    WonderVHS,
    WonderBoing,
    WonderNES,
    WonderN64,
    WonderAtari,
    WonderBreakout,
    WonderSnake,
    WonderAsteroids,
    WonderDoom,
    WonderPipe,
    WonderWinXP,
    WonderGlitch,
    WonderTypewriter,
    WonderZoom,
    WonderVinyl,
    WonderCassette,
    WonderVertigo,
    WonderStargate,
    WonderPsycho,
    WonderJaws,
    WonderET,
    WonderAlien,
    WonderExorcist,
    WonderGodzilla,
    WonderBladeRunner,
    WonderCloseEncounters,
    WonderTron,
    WonderJurassicPark,
    WonderIndiana,
    WonderMetropolis,
    WonderKingKong,
    WonderWizardOz,
    WonderGhostbusters,
    BML,
    Highway,
    Intersection,
    Roundabout,
    Interchange,
    GreenWave,
    MoonPhases,
    Constellations,
    Fractals,
    Primes,
    Fibonacci,
    Pi,
    Solids,
    Tessellations,
    Spirograph,
    WaterCycle,
    Coins,
    Flags,
    Knitting,
    Language,
    Pottery,
    Scripts,
    Weaving,
    Signs,
    MatterPhases,
    Walk,
    Yoga,
    Sorting,
    PredPrey,
    TuringMachine,
    Evolution,
    GameTheory,
    Erosion,
    Atlas,
    Convection,
    Entropy,
    MaxwellDemon,
    Network,
    Seismic,
    Tectonic,
    Ecosystem,
    # Slideshows (visual playlists)
    Title,
    AllVisuals,
    Chill,
    Energy,
    ArtGallery,
    Demoscene,
    Complexity,
    ScienceLab,
    MusicMix,
    Customs,
    Education,
    Naturalist,
    Demos,
    # Individual game demos
    AgarioDemo,
    ArkanoidDemo,
    AsteroidsDemo,
    BloonsDemo,
    BloonsTDDemo,
    BombermanDemo,
    BowlingDemo,
    BreakoutDemo,
    BurgerTimeDemo,
    CentipedeDemo,
    CheckersDemo,
    ChessDemo,
    Connect4Demo,
    DartsDemo,
    DefenderDemo,
    DigDugDemo,
    DonkeyKongDemo,
    FlappyDemo,
    FroggerDemo,
    GalagaDemo,
    Game2048Demo,
    GeometryDemo,
    Indy500Demo,
    InvadersDemo,
    JezzBallDemo,
    LightsOutDemo,
    LodeRunnerDemo,
    LunarLanderDemo,
    MancalaDemo,
    MonsterMazeDemo,
    MsPacManDemo,
    NightDriverDemo,
    OthelloDemo,
    PacManDemo,
    PinballDemo,
    PipeDreamDemo,
    PoolDemo,
    PongDemo,
    DoomDemo,
    QBertDemo,
    ShuffleboardDemo,
    SkiFreeDemo,
    SnakeDemo,
    SpaceCruiseDemo,
    StackDemo,
    StickRunnerDemo,
    TetrisDemo,
    TrashBlasterDemo,
]

__all__ = [
    'Visual',
    'Display',
    'Colors',
    'GRID_SIZE',
    'ALL_VISUALS',
    'Plasma',
    'Starfield',
    'Fire',
    'Matrix',
    'Life',
    'LifeLab',
    'Clock',
    'Weather',
    'DVD',
    'Lava',
    'Slime',
    'Solitaire',
    'Polaroid',
    'Road',
    'PAINTING_VISUALS',
    'Haeckel',
    'Audubon',
    'Merian',
    'Redoute',
    'Gould',
    'Mobius',
    'Lake',
    'Quarks',
    'Hodge',
    'Faders',
    'Ripples',
    'Aurora',
    'Gyre',
    'Rug',
    'Trance',
    'Wolfram',
    'Mitosis',
    'Balloons',
    'Boids',
    'Attractors',
    'Flux',
    'Cat',
    'Aquarium',
    'XORPattern',
    'Twister',
    'Rotozoom',
    'Rainbow',
    'Moire',
    'Cylon',
    'SineScroller',
    'CopperBars',
    'GalleryArt',
    'GallerySprites',
    'GalleryAutomata',
    'GalleryScience',
    'GalleryDigital',
    'GalleryEffects',
    'GallerySalon',
    'GalleryMuseum',
    'Gallery3D',
    'Win95Maze',
    'Cyclic',
    'ParticleLife',
    'Fireflies',
    'StarWarsCA',
    'Truchet',
    'Sandpile',
    'Percolation',
    'Settings',
    'Safety',
    'Mirror',
    'Gamma',
    'Timers',
    'TestPattern',
    'About',
    'SysInfo',
    'Credits',
    'Stats',
    'Controls',
    'Shutdown',
    'UsbShare',
    'Refresh',
    'IdleMix',
    'NewtonCradle',
    'DblPendulum',
    'OrbitsSolar',
    'OrbitsMulti',
    'Coulomb',
    'WaveTank',
    'Optics',
    'Radioactive',
    'TuringPatterns',
    'GrayScott',
    'HodgeLab',
    'RugLab',
    'CyclicLab',
    'Lenia',
    'LeniaLab',
    'Neurons',
    'FluidTunnel',
    'FluidInk',
    'FluidMixing',
    'FluidPlay',
    'FluidSculpt',
    'Earth',
    'Molecule',
    'Orbitals',
    'Electrons',
    'Lattice',
    'Proteins',
    'Peptides',
    'Periodic',
    'Microscope',
    'Cell',
    'DNA',
    'Spectroscope',
    'Oscilloscope',
    'Chladni',
    'Theremin',
    'Metronome',
    'Turntable',
    'DrumMachine',
    'Synthesizer',
    'ChordChart',
    'DrumRudiments',
    'LatinDNA',
    'LatinGrooves',
    'Sauces',
    'Flavors',
    'Baking',
    'Pantry',
    'Pasta',
    'Spices',
    'Knife',
    'WatchGears',
    'Camshaft',
    'GrandfatherClock',
    'Locomotive',
    'ModelT',
    'BeamEngine',
    'Singer',
    'Projector',
    'Typewriter',
    'MusicBox',
    'PianoRoll',
    'GutenbergPress',
    'Orrery',
    'Gyroscope',
    'Curta',
    'Jacquard',
    'Gramophone',
    'HurdyGurdy',
    'Antikythera',
    'Astrolabe',
    'Archimedes',
    'Crystallize',
    'Drift3D',
    'Testament',
    'BML',
    'Highway',
    'Intersection',
    'Roundabout',
    'Interchange',
    'GreenWave',
    'MoonPhases',
    'Constellations',
    'Fractals',
    'Primes',
    'Fibonacci',
    'Pi',
    'Solids',
    'Tessellations',
    'Spirograph',
    'WaterCycle',
    'Coins',
    'Flags',
    'Knitting',
    'Language',
    'Pottery',
    'Scripts',
    'Signs',
    'MatterPhases',
    'Sorting',
    'PredPrey',
    'TuringMachine',
    'Evolution',
    'GameTheory',
    'Erosion',
    'Atlas',
    'Convection',
    'Entropy',
    'MaxwellDemon',
    'Network',
    'Seismic',
    'Ecosystem',
    'Slideshow',
    'AllVisuals',
    'Chill',
    'Energy',
    'ArtGallery',
    'Demoscene',
    'Complexity',
    'ScienceLab',
    'MusicMix',
    'Customs',
    'Education',
    'Naturalist',
    'Demos',
    'DoomDemo',
    'AgarioDemo',
    'DefenderDemo',
    'MonsterMazeDemo',
]

# Load local/personal visuals (copyrighted content, user add-ons)
try:
    from .local import LOCAL_VISUALS
    ALL_VISUALS.extend(LOCAL_VISUALS)
except Exception:
    pass

# Religious / devotional content (Testament) ships only to the dev / personal
# cabinet, never to distribution cabinets. Gated on the .dev flag — the same flag
# start.sh and refresh.py use to choose the update track (main vs. release tag).
# Rationale carried over from the retired "Remove Testament from stable" commit:
# do not surface sacred scenes on distribution units without an explicit decision
# on cultural scope. The import stays so the dev cabinet keeps Testament.
_DEV_CABINET = os.path.exists(
    os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), '.dev')
)
if not _DEV_CABINET:
    ALL_VISUALS = [_v for _v in ALL_VISUALS if _v is not Testament]
    __all__ = [_n for _n in __all__ if _n != 'Testament']
