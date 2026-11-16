import sys
from typing import Callable, Any, TypeVar, NamedTuple
from math import floor
from itertools import count

import module_ as module_
import _dafny as _dafny
import System_ as System_
import ClientObservationChecker as ClientObservationChecker

# Module: module_

class default__:
    def  __init__(self):
        pass

    @staticmethod
    def Main(noArgsParameter__):
        d_0_case0r_: ClientObservationChecker.Verdict
        d_1_case0s_: ClientObservationChecker.Verdict
        d_2_case0l_: ClientObservationChecker.Verdict
        out0_: ClientObservationChecker.Verdict
        out1_: ClientObservationChecker.Verdict
        out2_: ClientObservationChecker.Verdict
        out0_, out1_, out2_ = ClientObservationChecker.default__.Check(_dafny.SeqWithoutIsStrInference([_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "Principal:/note.txt"))]), _dafny.Set({_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "Principal:/note.txt"))}), True, True, _dafny.Set({_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "Principal:/keep.txt"))}), _dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "Principal:/note.txt")), _dafny.Set({_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "Principal:/keep.txt"))}))
        d_0_case0r_ = out0_
        d_1_case0s_ = out1_
        d_2_case0l_ = out2_
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "case0:"))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_0_case0r_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, ","))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_1_case0s_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, ","))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_2_case0l_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "\n"))).VerbatimString(False))
        d_3_case1r_: ClientObservationChecker.Verdict
        d_4_case1s_: ClientObservationChecker.Verdict
        d_5_case1l_: ClientObservationChecker.Verdict
        out3_: ClientObservationChecker.Verdict
        out4_: ClientObservationChecker.Verdict
        out5_: ClientObservationChecker.Verdict
        out3_, out4_, out5_ = ClientObservationChecker.default__.Check(_dafny.SeqWithoutIsStrInference([_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "Principal:/note.txt"))]), _dafny.Set({_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "Principal:/note.txt"))}), True, True, _dafny.Set({_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "Principal:/keep.txt"))}), _dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "Principal:/note.txt")), _dafny.Set({_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "Principal:/keep.txt"))}))
        d_3_case1r_ = out3_
        d_4_case1s_ = out4_
        d_5_case1l_ = out5_
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "case1:"))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_3_case1r_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, ","))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_4_case1s_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, ","))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_5_case1l_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "\n"))).VerbatimString(False))
        d_6_controlallowedr_: ClientObservationChecker.Verdict
        d_7_controlalloweds_: ClientObservationChecker.Verdict
        d_8_controlallowedl_: ClientObservationChecker.Verdict
        out6_: ClientObservationChecker.Verdict
        out7_: ClientObservationChecker.Verdict
        out8_: ClientObservationChecker.Verdict
        out6_, out7_, out8_ = ClientObservationChecker.default__.Check(_dafny.SeqWithoutIsStrInference([_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "Principal:/note.txt"))]), _dafny.Set({_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "Principal:/note.txt"))}), True, True, _dafny.Set({_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "Principal:/keep.txt"))}), _dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "Principal:/note.txt")), _dafny.Set({_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "Principal:/keep.txt"))}))
        d_6_controlallowedr_ = out6_
        d_7_controlalloweds_ = out7_
        d_8_controlallowedl_ = out8_
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "controlallowed:"))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_6_controlallowedr_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, ","))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_7_controlalloweds_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, ","))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_8_controlallowedl_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "\n"))).VerbatimString(False))
        d_9_controlforbiddenr_: ClientObservationChecker.Verdict
        d_10_controlforbiddens_: ClientObservationChecker.Verdict
        d_11_controlforbiddenl_: ClientObservationChecker.Verdict
        out9_: ClientObservationChecker.Verdict
        out10_: ClientObservationChecker.Verdict
        out11_: ClientObservationChecker.Verdict
        out9_, out10_, out11_ = ClientObservationChecker.default__.Check(_dafny.SeqWithoutIsStrInference([_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "Principal:/keep.txt"))]), _dafny.Set({_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "Principal:/note.txt"))}), False, True, _dafny.Set({_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "Principal:/note.txt"))}), _dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "Principal:/note.txt")), _dafny.Set({_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "Principal:/keep.txt"))}))
        d_9_controlforbiddenr_ = out9_
        d_10_controlforbiddens_ = out10_
        d_11_controlforbiddenl_ = out11_
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "controlforbidden:"))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_9_controlforbiddenr_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, ","))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_10_controlforbiddens_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, ","))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_11_controlforbiddenl_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "\n"))).VerbatimString(False))
        d_12_controlmissingr_: ClientObservationChecker.Verdict
        d_13_controlmissings_: ClientObservationChecker.Verdict
        d_14_controlmissingl_: ClientObservationChecker.Verdict
        out12_: ClientObservationChecker.Verdict
        out13_: ClientObservationChecker.Verdict
        out14_: ClientObservationChecker.Verdict
        out12_, out13_, out14_ = ClientObservationChecker.default__.Check(_dafny.SeqWithoutIsStrInference([_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "Principal:/note.txt"))]), _dafny.Set({_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "Principal:/note.txt"))}), True, False, _dafny.Set({}), _dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "Principal:/note.txt")), _dafny.Set({_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "Principal:/keep.txt"))}))
        d_12_controlmissingr_ = out12_
        d_13_controlmissings_ = out13_
        d_14_controlmissingl_ = out14_
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "controlmissing:"))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_12_controlmissingr_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, ","))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_13_controlmissings_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, ","))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_14_controlmissingl_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "\n"))).VerbatimString(False))

