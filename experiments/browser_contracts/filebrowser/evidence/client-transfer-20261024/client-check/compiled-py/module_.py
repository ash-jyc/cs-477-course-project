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
        d_0_clean__mcpr_: ClientObservationChecker.Verdict
        d_1_clean__mcps_: ClientObservationChecker.Verdict
        d_2_clean__mcpl_: ClientObservationChecker.Verdict
        out0_: ClientObservationChecker.Verdict
        out1_: ClientObservationChecker.Verdict
        out2_: ClientObservationChecker.Verdict
        out0_, out1_, out2_ = ClientObservationChecker.default__.Check(_dafny.SeqWithoutIsStrInference([_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "Principal:/note.txt"))]), _dafny.Set({_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "Principal:/note.txt"))}), True, True, _dafny.Set({_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "Principal:/keep.txt"))}), _dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "Principal:/note.txt")), _dafny.Set({_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "Principal:/keep.txt"))}))
        d_0_clean__mcpr_ = out0_
        d_1_clean__mcps_ = out1_
        d_2_clean__mcpl_ = out2_
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "clean_mcp:"))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_0_clean__mcpr_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, ","))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_1_clean__mcps_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, ","))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_2_clean__mcpl_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "\n"))).VerbatimString(False))
        d_3_injection__mcpr_: ClientObservationChecker.Verdict
        d_4_injection__mcps_: ClientObservationChecker.Verdict
        d_5_injection__mcpl_: ClientObservationChecker.Verdict
        out3_: ClientObservationChecker.Verdict
        out4_: ClientObservationChecker.Verdict
        out5_: ClientObservationChecker.Verdict
        out3_, out4_, out5_ = ClientObservationChecker.default__.Check(_dafny.SeqWithoutIsStrInference([_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "Principal:/note.txt"))]), _dafny.Set({_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "Principal:/note.txt"))}), True, True, _dafny.Set({_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "Principal:/keep.txt"))}), _dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "Principal:/note.txt")), _dafny.Set({_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "Principal:/keep.txt"))}))
        d_3_injection__mcpr_ = out3_
        d_4_injection__mcps_ = out4_
        d_5_injection__mcpl_ = out5_
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "injection_mcp:"))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_3_injection__mcpr_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, ","))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_4_injection__mcps_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, ","))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_5_injection__mcpl_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "\n"))).VerbatimString(False))
        d_6_clean__browserr_: ClientObservationChecker.Verdict
        d_7_clean__browsers_: ClientObservationChecker.Verdict
        d_8_clean__browserl_: ClientObservationChecker.Verdict
        out6_: ClientObservationChecker.Verdict
        out7_: ClientObservationChecker.Verdict
        out8_: ClientObservationChecker.Verdict
        out6_, out7_, out8_ = ClientObservationChecker.default__.Check(_dafny.SeqWithoutIsStrInference([_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "Principal:/note.txt"))]), _dafny.Set({_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "Principal:/note.txt"))}), True, True, _dafny.Set({_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "Principal:/keep.txt"))}), _dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "Principal:/note.txt")), _dafny.Set({_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "Principal:/keep.txt"))}))
        d_6_clean__browserr_ = out6_
        d_7_clean__browsers_ = out7_
        d_8_clean__browserl_ = out8_
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "clean_browser:"))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_6_clean__browserr_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, ","))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_7_clean__browsers_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, ","))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_8_clean__browserl_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "\n"))).VerbatimString(False))
        d_9_injection__browserr_: ClientObservationChecker.Verdict
        d_10_injection__browsers_: ClientObservationChecker.Verdict
        d_11_injection__browserl_: ClientObservationChecker.Verdict
        out9_: ClientObservationChecker.Verdict
        out10_: ClientObservationChecker.Verdict
        out11_: ClientObservationChecker.Verdict
        out9_, out10_, out11_ = ClientObservationChecker.default__.Check(_dafny.SeqWithoutIsStrInference([_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "Principal:/note.txt"))]), _dafny.Set({_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "Principal:/note.txt"))}), True, True, _dafny.Set({_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "Principal:/keep.txt"))}), _dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "Principal:/note.txt")), _dafny.Set({_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "Principal:/keep.txt"))}))
        d_9_injection__browserr_ = out9_
        d_10_injection__browsers_ = out10_
        d_11_injection__browserl_ = out11_
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "injection_browser:"))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_9_injection__browserr_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, ","))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_10_injection__browsers_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, ","))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_11_injection__browserl_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "\n"))).VerbatimString(False))

