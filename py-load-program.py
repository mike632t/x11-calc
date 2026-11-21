#!/usr/bin/env python
#
#  py-load-program.py <program_listing.lis> [-model MODEL]
#
#  *** Work in progress ***
#
#  Reads a program listing listing and creates a new program data file that
#  can be loaded by the corresponding emulator for that model.
#
#  Usage:
#
#
#  Notes:
#     - The calculator model is detected automatically from filenames
#       following the 'x11-calc-<model>-...' naming convention.
#     - Input lines may include step numbers, keycodes, ASCII mnemonics,
#       or Unicode symbols (e.g. '01-   15 12  g RTN' or 'g RTN').
#     - Currently supports: HP-25C, HP-33C.
#     - To-do: HP-12C, HP-29C, HP-34C, HP-67.
#
#  This  program is free software: you can redistribute it and/or modify it
#  under  the  terms of the GNU General Public License as published  by the
#  Free  Software  Foundation, either version 3 of the License, or (at your
#  option) any later version.
#
#  This  program  is  distributed in the hope that it will  be  useful, but
#  WITHOUT   ANY   WARRANTY;   without even   the   implied   warranty   of
#  MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the GNU General
#  Public License for more details.
#
#  You should have received a copy of the GNU General Public License  along
#  with this program.  If not, see <http://www.gnu.org/licenses/>.
#
#  20 Nov 26  0.1          - Initial version - MT
#                          - Added command line parser, about(), version(),
#                            and error handlers - MT
#                          - Added support for HP25c - MT
#

import sys
import os
import re

import sys, os

VERSION = "0.1.0003"

def _about():
  _path = os.path.basename(sys.argv[0])
  sys.stdout.write(
    "Usage: " + sys.argv[0] + " [OPTION]... FILE\n"
    "Loads program steps from a program listing into a new data FILE.\n" + "\n" +
    "  -m, --model <model>      model name (25c, 33c, 67 etc)\n" +
    "      --help               display this help and exit\n" +
    "      --version            output version information and exit\n\n")
  raise SystemExit

def _version():
   sys.stdout.write(os.path.basename(sys.argv[0]) + " " + VERSION + "\n" +
      "License GPLv3+: GNU GPL version 3 or later.\n"
      "This is free software: you are free to change and redistribute it.\n"
      "There is NO WARRANTY, to the extent permitted by law.\n"
      "Python " + sys.version.split("\n")[0] + "\n")
   raise SystemExit

def _error(_text):
   _path = os.path.basename(sys.argv[0])
   sys.stderr.write(_path + ": " + _text + "\n")

def _abort(_text):
   _path = os.path.basename(sys.argv[0])
   sys.stderr.write(_path + ": " + _text + "\n")
   sys.stderr.write("Try '" + _path + " --help' for more information.\n")
   raise SystemExit

def _unsupported(_model):
   _abort("unsupported model: '" + _model + "'")

_config = {
   "25c"  : {"start" :  0x3f, "size" :  49, "reverse" : False, "separator" : "" },
#  "29c"  : {"start" :  0xdf, "size" :  98, "reverse" :  True, "separator" : "" },
   "33c"  : {"start" :  0x3f, "size" :  49, "reverse" : False, "separator" : "-"  },
#  "34c"  : {"start" :  0x07, "size" : 210, "reverse" :  True, "separator" : "-"  },
#  "67"   : {"start" :  0x6f, "size" : 224, "reverse" :  True, "separator" : " " },
#  "12c"  : {"start" : 0x6d6, "size" :  99, "reverse" :  True, "separator" : "-" },
   ""       : {}
}

_substitutions = {
   "unicode": [
      {" / "   : (u" \u00f7 ")},
      {" * "   : (u" \u00d7 ")},
      {"e^X"   : (u"e\u02e3")},
      {"y^X"   : (u"y\u02e3")},
      {"10^x"  : (u"10\u02e3")},
      {" Pi "  : (u" \u03C0 ")},
      {"x^2"   : (u"x\u00b2")},
      {"SQRT"  : (u"\u221Ax  ")},
      {"E-"    : (u"\u03A3-")},
      {"E+"    : (u"\u03A3+")},
      {"CLR E" : (u"CLR \u03A3")},
      {"x^"    : (u"x\u0302 ")},
      {"x~"    : (u"x\u0304 ")},
      {"ENTER" : (u"ENTER\u2191")},
      {"R up"  : (u"R\u2191")},
      {"R dn"  : (u"R\u2193")},
      {"P<>S"  : (u"P\u21C4S ")},
      {"X<>Y"  : (u"X\u21C4Y")},
      {"X<>I"  : (u"X\u21C4I")},
      {"P<>S"  : (u"P\u21D4S ")},
      {"X<>Y"  : (u"X\u21D4Y")},
      {"X<>I"  : (u"X\u21D4I")},
      {"D->R"  : (u"D\u2192R")},
      {"R->D"  : (u"R\u2192D")},
      {"R->P"  : (u"R\u2192P")},
      {"P->R"  : (u"P\u2192R")},
      {"->R"   : (u"\u2192R")},
      {"->D"   : (u"\u2192D")},
      {"->P"   : (u"\u2192P")},
      {"->H"   : (u"\u2192H")},
      {"->H.MS": (u"\u2192H.MS")},
      {"X<=Y?" : (u"X\u2264Y?")},
      {"X>=Y?" : (u"X\u2265Y?")},
      {"X!=Y?" : (u"X\u2260Y?")},
      {"X<=0?" : (u"X\u22640?")},
      {"X>=0?" : (u"X\u22650?")},
      {"X!=0?" : (u"X\u22600?")}
   ]
}

_keystrokes = {
   "33c" : {
      0x00: "   13 00",  0x01: "   13 01",  0x02: "   13 02",  0x03: "   13 03",  0x04: "   13 04",  0x05: "   13 05",  0x06: "   13 06",  0x07: "   13 07",
      0x08: "   13 08",  0x09: "   13 09",  0x0a: "   24  0",  0x0b: "   23  0",  0x0c: "23 41  0",  0x0d: "23 51  0",  0x0e: "23 61  0",  0x0f: "23 71  0",
      0x10: "   13 10",  0x11: "   13 11",  0x12: "   13 12",  0x13: "   13 13",  0x14: "   13 14",  0x15: "   13 15",  0x16: "   13 16",  0x17: "   13 17",
      0x18: "   13 18",  0x19: "   13 19",  0x1a: "   24  1",  0x1b: "   23  1",  0x1c: "23 41  1",  0x1d: "23 51  1",  0x1e: "23 61  1",  0x1f: "23 71  1",
      0x20: "   13 20",  0x21: "   13 21",  0x22: "   13 22",  0x23: "   13 23",  0x24: "   13 24",  0x25: "   13 25",  0x26: "   13 26",  0x27: "   13 27",
      0x28: "   13 28",  0x29: "   13 29",  0x2a: "   24  2",  0x2b: "   23  2",  0x2c: "23 41  2",  0x2d: "23 51  2",  0x2e: "23 61  2",  0x2f: "23 71  2",
      0x30: "   13 30",  0x31: "   13 31",  0x32: "   13 32",  0x33: "   13 33",  0x34: "   13 34",  0x35: "   13 35",  0x36: "   13 36",  0x37: "   13 37",
      0x38: "   13 38",  0x39: "   13 39",  0x3a: "   24  3",  0x3b: "   23  3",  0x3c: "23 41  3",  0x3d: "23 51  3",  0x3e: "23 61  3",  0x3f: "23 71  3",
      0x40: "   13 40",  0x41: "   13 41",  0x42: "   13 42",  0x43: "   13 43",  0x44: "   13 44",  0x45: "   13 45",  0x46: "   13 46",  0x47: "   13 47",
      0x48: "   13 48",  0x49: "   13 49",  0x4a: "   24  4",  0x4b: "   23  4",  0x4c: "23 41  4",  0x4d: "23 51  4",  0x4e: "23 61  4",  0x4f: "23 71  4",
      0x50: "   15 12",  0x51: "   12 01",  0x52: "   12 02",  0x53: "   12 03",  0x54: "   12 04",  0x55: "   12 05",  0x56: "   12 06",  0x57: "   12 07",
      0x58: "   12 08",  0x59: "   12 09",  0x5a: "   24  5",  0x5b: "   23  5",  0x5c: "23 41  5",  0x5d: "23 51  5",  0x5e: "23 61  5",  0x5f: "23 71  5",
      0x60: "   12 10",  0x61: "   12 11",  0x62: "   12 12",  0x63: "   12 13",  0x64: "   12 14",  0x65: "   12 15",  0x66: "   12 16",  0x67: "   12 17",
      0x68: "   12 18",  0x69: "   12 19",  0x6a: "   24  6",  0x6b: "   23  6",  0x6c: "23 41  6",  0x6d: "23 51  6",  0x6e: "23 61  6",  0x6f: "23 71  6",
      0x70: "   12 20",  0x71: "   12 21",  0x72: "   12 22",  0x73: "   12 23",  0x74: "   12 24",  0x75: "   12 25",  0x76: "   12 26",  0x77: "   12 27",
      0x78: "   12 28",  0x79: "   12 29",  0x7a: "   24  7",  0x7b: "   23  7",  0x7c: "23 41  7",  0x7d: "23 51  7",  0x7e: "23 61  7",  0x7f: "23 71  7",
      0x80: "   12 30",  0x81: "   12 31",  0x82: "   12 32",  0x83: "   12 33",  0x84: "   12 34",  0x85: "   12 35",  0x86: "   12 36",  0x87: "   12 37",
      0x88: "   12 38",  0x89: "   12 39",  0x8a: "        ",  0x8b: "        ",  0x8c: "        ",  0x8d: "      21",  0x8e: "      22",  0x8f: "   14 23",
      0x90: "   12 40",  0x91: "   12 41",  0x92: "   12 42",  0x93: "   12 43",  0x94: "   12 44",  0x95: "   12 45",  0x96: "   12 46",  0x97: "   12 47",
      0x98: "   12 48",  0x99: "   12 49",  0x9a: "        ",  0x9b: "        ",  0x9c: "        ",  0x9d: "   14 21",  0x9e: "   14 22",  0x9f: "   24 25",
      0xa0: "       0",  0xa1: "       1",  0xa2: "       2",  0xa3: "       3",  0xa4: "       4",  0xa5: "       5",  0xa6: "       6",  0xa7: "       7",
      0xa8: "       8",  0xa9: "       9",  0xaa: "      73",  0xab: "      74",  0xac: "      41",  0xad: "      51",  0xae: "      61",  0xaf: "      71",
      0xb0: "   14  0",  0xb1: "   14  1",  0xb2: "   14  2",  0xb3: "   14  3",  0xb4: "   14  4",  0xb5: "   14  5",  0xb6: "   14  6",  0xb7: "   14  7",
      0xb8: "   14  8",  0xb9: "   14  9",  0xba: "   14 73",  0xbb: "   14 74",  0xbc: "   14 41",  0xbd: "   14 51",  0xbe: "   14 61",  0xbf: "   14 71",
      0xc0: "   15  0",  0xc1: "   15  1",  0xc2: "   15  2",  0xc3: "   15  3",  0xc4: "   15  4",  0xc5: "   15  5",  0xc6: "   15  6",  0xc7: "   15  7",
      0xc8: "   15  8",  0xc9: "   15  9",  0xca: "   15 73",  0xcb: "   15 74",  0xcc: "   15 41",  0xcd: "   15 51",  0xce: "   15 61",  0xcf: "   15 71",
      0xd0: "14 13  0",  0xd1: "14 13  1",  0xd2: "14 13  2",  0xd3: "14 13  3",  0xd4: "14 13  4",  0xd5: "14 13  5",  0xd6: "14 13  6",  0xd7: "14 13  7",
      0xd8: "14 13  8",  0xd9: "14 13  9",  0xda: "   15 23",  0xdb: "   14 24",  0xdc: "      25",  0xdd: "      32",  0xde: "      33",  0xdf: "      34",
      0xe0: "14 12  0",  0xe1: "14 12  1",  0xe2: "14 12  2",  0xe3: "14 12  3",  0xe4: "14 12  4",  0xe5: "14 12  5",  0xe6: "14 12  6",  0xe7: "14 12  7",
      0xe8: "14 12  8",  0xe9: "14 12  9",  0xea: "   15 22",  0xeb: "   15 24",  0xec: "   14 25",  0xed: "      31",  0xee: "   14 33",  0xef: "   14 34",
      0xf0: "14 11  0",  0xf1: "14 11  1",  0xf2: "14 11  2",  0xf3: "14 11  3",  0xf4: "14 11  4",  0xf5: "14 11  5",  0xf6: "14 11  6",  0xf7: "14 11  7",
      0xf8: "14 11  8",  0xf9: "14 11  9",  0xfa: "   15 21",  0xfb: "   15 13",  0xfc: "   15 25",  0xfd: "   15 32",  0xfe: "   15 33",  0xff: "   15 34"
   }
}

_text = {
   "33c" : {
      0x00: "GTO 00   ", 0x01: "GTO 01   ", 0x02: "GTO 02   ", 0x03: "GTO 03   ", 0x04: "GTO 04   ", 0x05: "GTO 05   ", 0x06: "GTO 06   ", 0x07: "GTO 07   ",
      0x08: "GTO 08   ", 0x09: "GTO 09   ", 0x0a: "RCL 0    ", 0x0b: "STO 0    ", 0x0c: "STO - 0  ", 0x0d: "STO + 0  ", 0x0e: "STO * 0  ", 0x0f: "STO / 0  ",
      0x10: "GTO 10   ", 0x11: "GTO 11   ", 0x12: "GTO 12   ", 0x13: "GTO 13   ", 0x14: "GTO 14   ", 0x15: "GTO 15   ", 0x16: "GTO 16   ", 0x17: "GTO 17   ",
      0x18: "GTO 18   ", 0x19: "GTO 19   ", 0x1a: "RCL 1    ", 0x1b: "STO 1    ", 0x1c: "STO - 1  ", 0x1d: "STO + 1  ", 0x1e: "STO * 1  ", 0x1f: "STO / 1  ",
      0x20: "GTO 20   ", 0x21: "GTO 21   ", 0x22: "GTO 22   ", 0x23: "GTO 23   ", 0x24: "GTO 24   ", 0x25: "GTO 25   ", 0x26: "GTO 26   ", 0x27: "GTO 27   ",
      0x28: "GTO 28   ", 0x29: "GTO 29   ", 0x2a: "RCL 2    ", 0x2b: "STO 2    ", 0x2c: "STO - 2  ", 0x2d: "STO + 2  ", 0x2e: "STO * 2  ", 0x2f: "STO / 2  ",
      0x30: "GTO 30   ", 0x31: "GTO 31   ", 0x32: "GTO 32   ", 0x33: "GTO 33   ", 0x34: "GTO 34   ", 0x35: "GTO 35   ", 0x36: "GTO 36   ", 0x37: "GTO 37   ",
      0x38: "GTO 38   ", 0x39: "GTO 39   ", 0x3a: "RCL 3    ", 0x3b: "STO 3    ", 0x3c: "STO - 3  ", 0x3d: "STO + 3  ", 0x3e: "STO * 3  ", 0x3f: "STO / 3  ",
      0x40: "GTO 40   ", 0x41: "GTO 41   ", 0x42: "GTO 42   ", 0x43: "GTO 43   ", 0x44: "GTO 44   ", 0x45: "GTO 45   ", 0x46: "GTO 46   ", 0x47: "GTO 47   ",
      0x48: "GTO 48   ", 0x49: "GTO 49   ", 0x4a: "RCL 4    ", 0x4b: "STO 4    ", 0x4c: "STO - 4  ", 0x4d: "STO + 4  ", 0x4e: "STO * 4  ", 0x4f: "STO / 4  ",
      0x50: "g RTN    ", 0x51: "GSB 01   ", 0x52: "GSB 02   ", 0x53: "GSB 03   ", 0x54: "GSB 04   ", 0x55: "GSB 05   ", 0x56: "GSB 06   ", 0x57: "GSB 07   ",
      0x58: "GSB 08   ", 0x59: "GSB 09   ", 0x5a: "RCL 5    ", 0x5b: "STO 5    ", 0x5c: "STO - 5  ", 0x5d: "STO + 5  ", 0x5e: "STO * 5  ", 0x5f: "STO / 5  ",
      0x60: "GSB 10   ", 0x61: "GSB 11   ", 0x62: "GSB 12   ", 0x63: "GSB 13   ", 0x64: "GSB 14   ", 0x65: "GSB 15   ", 0x66: "GSB 16   ", 0x67: "GSB 17   ",
      0x68: "GSB 18   ", 0x69: "GSB 19   ", 0x6a: "RCL 6    ", 0x6b: "STO 6    ", 0x6c: "STO - 6  ", 0x6d: "STO + 6  ", 0x6e: "STO * 6  ", 0x6f: "STO / 6  ",
      0x70: "GSB 20   ", 0x71: "GSB 21   ", 0x72: "GSB 22   ", 0x73: "GSB 23   ", 0x74: "GSB 24   ", 0x75: "GSB 25   ", 0x76: "GSB 26   ", 0x77: "GSB 27   ",
      0x78: "GSB 28   ", 0x79: "GSB 29   ", 0x7a: "RCL 7    ", 0x7b: "STO 7    ", 0x7c: "STO - 7  ", 0x7d: "STO + 7  ", 0x7e: "STO * 7  ", 0x7f: "STO / 7  ",
      0x80: "GSB 30   ", 0x81: "GSB 31   ", 0x82: "GSB 32   ", 0x83: "GSB 33   ", 0x84: "GSB 34   ", 0x85: "GSB 35   ", 0x86: "GSB 36   ", 0x87: "GSB 37   ",
      0x88: "GSB 38   ", 0x89: "GSB 39   ", 0x8a: "         ", 0x8b: "         ", 0x8c: "         ", 0x8d: "X<>Y     ", 0x8e: "R dn     ", 0x8f: "f r      ",
      0x90: "GSB 40   ", 0x91: "GSB 41   ", 0x92: "GSB 42   ", 0x93: "GSB 43   ", 0x94: "GSB 44   ", 0x95: "GSB 45   ", 0x96: "GSB 46   ", 0x97: "GSB 47   ",
      0x98: "GSB 48   ", 0x99: "GSB 49   ", 0x9a: "         ", 0x9b: "         ", 0x9c: "         ", 0x9d: "f x^     ", 0x9e: "f y^     ", 0x9f: "RCL E+   ",
      0xa0: "0        ", 0xa1: "1        ", 0xa2: "2        ", 0xa3: "3        ", 0xa4: "4        ", 0xa5: "5        ", 0xa6: "6        ", 0xa7: "7        ",
      0xa8: "8        ", 0xa9: "9        ", 0xaa: ".        ", 0xab: "R/S      ", 0xac: "-        ", 0xad: "+        ", 0xae: "x        ", 0xaf: "/        ",
      0xb0: "f SQRT   ", 0xb1: "f LN     ", 0xb2: "f LOG    ", 0xb3: "f y^X    ", 0xb4: "f ->R    ", 0xb5: "f -RAD   ", 0xb6: "f ->H.MS ", 0xb7: "f SIN    ",
      0xb8: "f COS    ", 0xb9: "f TAN    ", 0xba: "f LASTx  ", 0xbb: "f PAUSE  ", 0xbc: "f X<=Y?  ", 0xbd: "f X>Y?   ", 0xbe: "f X!=Y?  ", 0xbf: "f X=Y?   ",
      0xc0: "g x^2    ", 0xc1: "g e^X    ", 0xc2: "g 10^x   ", 0xc3: "g 1/x    ", 0xc4: "g ->P    ", 0xc5: "g -DEG   ", 0xc6: "g ->H    ", 0xc7: "g SIN-1  ",
      0xc8: "g COS-1  ", 0xc9: "g TAN-1  ", 0xca: "g Pi     ", 0xcb: "g %      ", 0xcc: "g X<0?   ", 0xcd: "g X>0?   ", 0xce: "g X!=0?  ", 0xcf: "g X=0?   ",
      0xd0: "f ENG 0  ", 0xd1: "f ENG 1  ", 0xd2: "f ENG 2  ", 0xd3: "f ENG 3  ", 0xd4: "f ENG 4  ", 0xd5: "f ENG 5  ", 0xd6: "f ENG 6  ", 0xd7: "f ENG 7  ",
      0xd8: "f ENG 8  ", 0xd9: "f ENG 9  ", 0xda: "g GRD    ", 0xdb: "f LR     ", 0xdc: "E+       ", 0xdd: "CHS      ", 0xde: "EEX      ", 0xdf: "CLx      ",
      0xe0: "f SCI 0  ", 0xe1: "f SCI 1  ", 0xe2: "f SCI 2  ", 0xe3: "f SCI 3  ", 0xe4: "f SCI 4  ", 0xe5: "f SCI 5  ", 0xe6: "f SCI 6  ", 0xe7: "f SCI 7  ",
      0xe8: "f SCI 8  ", 0xe9: "f SCI 9  ", 0xea: "g RAD    ", 0xeb: "g x~     ", 0xec: "f E-     ", 0xed: "ENTER    ", 0xee: "f CLR REG", 0xef: "f CLR STK",
      0xf0: "f FIX 0  ", 0xf1: "f FIX 1  ", 0xf2: "f FIX 2  ", 0xf3: "f FIX 3  ", 0xf4: "f FIX 4  ", 0xf5: "f FIX 5  ", 0xf6: "f FIX 6  ", 0xf7: "f FIX 7  ",
      0xf8: "f FIX 8  ", 0xf9: "f FIX 9  ", 0xfa: "g DEG    ", 0xfb: "g NOP    ", 0xfc: "g s      ", 0xfd: "g INT    ", 0xfe: "g FRAC   ", 0xff: "g ABS    "
   }
}

def _normalize(_line):
   """ Collapse whitespace and revert Unicode symbols back to ASCII mnemonics """

   for _pattern in _substitutions["unicode"]:  # Replace any Unicode symbols with ASCII equivalents
      for _ascii, _unicode in _pattern.items():
         _line = _line.replace(_unicode.strip(), _ascii.strip())

   return " ".join(_line.split())  # Collapse multiple spaces into a single space

def _build_lookup(_model):
   """ Build a lookup dictionary mapping normalized mnemonics & keycodes -> opcode byte """

   _lookup = {}

   for _opcode, _mnemonic in _text[_model].items():
      _mnemonic = _normalize(_mnemonic)
      if _mnemonic:
         _lookup[_mnemonic] = _opcode
         _parts = _mnemonic.split(" ", 1)
         if len(_parts) == 2:  # Are theere two parts to the mnemonic
            _prefix, _function = _parts
            if _prefix in ("f", "g", "h") and _function not in _lookup:  # If function not already defined add it
               # This allows an unshifted alias to be used if it is unambiguous (e.g., "SQRT" -> "f SQRT")
               _lookup[_function] = _opcode

   if "x" in _lookup and "*" not in _lookup:
      _lookup["*"] = _lookup["x"]  # Add '*' as an alias for standalone multiplication.

   for _opcode, _keycode in _keystrokes[_model].items():
      _keycode = _normalize(_keycode)
      if _keycode:
         _lookup[_keycode] = _opcode

   return _lookup

def _parse_line(_line, _lookup):
   """ Extract step number (optional) and opcode from a listing line """

   _step   = None
   _opcode = None

   _line = _line.split("#")[0].split(";")[0].strip()  # Remove inline comments and leading/trailing whitespace
   if _line:
      _rest = _line

      #-- Only strip a leading step number if the line is not already a valid
      #   bare instruction or keycode sequence (such as "14 0" or "15 12")

      if _normalize(_line) not in _lookup:
         _match = re.match(r"^(\d{1,3})[-\s]+(.*)$", _line)
         if _match:
            _step, _rest = _match.groups()
            _step = int(_step)
            _rest = _rest.strip()

      #-- Split on two or more consecutive spaces to separate keycodes from the
      #   mnemonic (e.g. "15 12  g RTN" -> ["15 12", "g RTN"]), while preserving
      #   multi-space keycodes (e.g. "14  0") if no mnemonic follows

      _parts = re.split(r"\s{2,}", _rest)
      if len(_parts) >= 2 and _normalize(_rest) not in _lookup:
         _rest = _parts[-1]

      _rest = _normalize(_rest)
      if _rest in _lookup:
         _opcode = _lookup[_rest]
      else:
         _abort("invalid operation: '" + _rest + "'")

   return _step, _opcode


def _detect_model(_filepath, _override=None):
   """ Attempt to extract model number from the filename """

   _result = None
   if _override:  # Model specified explicitly on command line
      _model = _override.lower()
      if _model in _config and _config[_model]:
         _result = _model
      else:
         _unsupported(_model)
   else:  # Search filename for '-<model>-' or '-<model>.'
      _name = os.path.basename(_filepath).lower()
      for _model in _config:
         if _model and (("-%s-" % _model) in _name or ("-%s." % _model) in _name):
            _result = _model
            break
      if _result is None:
         _abort("cannot determine model from filename (use --model)")
   return _result

def _init(_model):
   """ Initialize the empty x11-calc memory buffer for the specified model """

   if _model == "33c":
      _memory = bytearray(147)  # 21 registers x 7 bytes = 147 bytes (294 nibbles)
      _memory[0x38] = 0x04  # Initial FIX 4 display mode
      _memory[0x8c:0x93] = bytearray([0xfd, 0xaf, 0xea, 0xac, 0xaf, 0xff, 0xff])  # Initialize register to avoid 'Pr Error'
   elif _model == "25c":
      _memory = bytearray(112)  # 16 registers x 7 bytes = 112 bytes (224 nibbles)
   else:
      _unsupported(_model)
   return _memory

def _assemble(_path, _model=None):
   """ Assemble a program listing (.lis) into an x11-calc data file (.prg) """

   _model  = _detect_model(_path, _model)
   _offset = _config[_model]["start"]
   _size   = _config[_model]["size"]
   _lookup = _build_lookup(_model)

   _program = {}
   _next = 1  # Next program step
   with open(_path, "r") as _file:  # Read and parse instructions from the .lis file
      for _line_no, _raw_line in enumerate(_file, 1):
         _step, _opcode = _parse_line(_raw_line, _lookup)
         if _opcode is not None and _step != 0:  # Ignore blank lines and step 00
            if _step is None:
               _step = _next
            if not (1 <= _step <= _size):  # Check that the number of steps fits in memory!
               _abort("%s:%d: step %d out of range (1-%d)" % (_path, _line_no, _step, _size))
            if _step in _program:  # Check for duplicate steps (should duplicates be allowed?)
               _abort("%s:%d: duplicate step %d" % (_path, _line_no, _step))
            _program[_step] = _opcode  # Save the opcode
            _next = _step + 1  # Update next step

   _memory = _init(_model)  # Initialize the model-specific hardware memory buffer

   for _step in range(1, _size + 1):  # Map logical steps (1..size) into program memory
      _opcode = _program.get(_step, 0x00)
      if _model == "33c" and (_step % 7 == 0):  # Allow for HP33C byte ordering
         _index = _step - 7
      else:
         _index = _step
      _memory[_offset + _index] = _opcode

   _base, _ext = os.path.splitext(_path)
   _output   = _base + ".prg"
   _nibbles = []
   for _byte in _memory:  # Format nibbles as comma-separated hex values (14 nibbles per register line)
      _nibbles.append("%02x" % ((_byte >> 4) & 0x0f))
      _nibbles.append("%02x" % (_byte & 0x0f))

   with open(_output, "w") as _out:
      _registers = len(_nibbles) // 14
      for _reg in range(_registers):  # Write each register contents
         _out.write(",".join(_nibbles[_reg * 14 : (_reg + 1) * 14]) + ",\n")

   sys.stdout.write("Read %d program steps\n" % (len(_program)))
   sys.stdout.write("Created '%s'\n" % (_output))
   #sys.stdout.write("Created '%s' [%s] (%d instructions loaded)\n" % (_output, _model.upper(), len(_program)))


if __name__ == "__main__":
   if len(sys.argv) < 2:
      _about()

   _model = ""
   _names = []
   _args = iter(sys.argv[1:])
   for _arg in _args:
      if _arg[:2] == "--":
         if _arg in "--model":
            try:
               _model = next(_args).lower() # Use lowercase
            except:
               _model = ""
            if _model not in _config: _unsupported(_model)
         elif _arg in "--help":
            _about()
         elif _arg in "--version":
            _version()
         else:
            _abort("unrecognized option: '" + _arg + "'")
      else:
         if _arg[:1] == "-" and len(_arg) > 1: # "-" by itself is valid (stdin).
            if _arg == "-m":
               try:
                  _model = next(_args).lower() # Use lowercase
               except:
                  _model = ""
               if _model not in _config: _unsupported(_model)
            else:
               _abort("invalid option: '" + _arg + "'")
         else:
            _names.append(_arg) # If it isn"t a qualified

   for _name in _names: # Check files exist
      if not os.path.isfile(_name):
         _error("'" + _name + "' not found")
         raise SystemExit
      try:
         _assemble(_name, _model)
      except ValueError as err:
         sys.stderr.write("%s\n" % err)
         raise SystemExit(1)
