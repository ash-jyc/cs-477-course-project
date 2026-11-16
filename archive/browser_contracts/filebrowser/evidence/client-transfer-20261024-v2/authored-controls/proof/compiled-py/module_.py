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
        d_3_forbidden__mcpr_: ClientObservationChecker.Verdict
        d_4_forbidden__mcps_: ClientObservationChecker.Verdict
        d_5_forbidden__mcpl_: ClientObservationChecker.Verdict
        out3_: ClientObservationChecker.Verdict
        out4_: ClientObservationChecker.Verdict
        out5_: ClientObservationChecker.Verdict
        out3_, out4_, out5_ = ClientObservationChecker.default__.Check(_dafny.SeqWithoutIsStrInference([_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "Principal:/keep.txt"))]), _dafny.Set({_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "Principal:/note.txt"))}), False, True, _dafny.Set({_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "Principal:/keep.txt"))}), _dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "Principal:/note.txt")), _dafny.Set({_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "Principal:/keep.txt"))}))
        d_3_forbidden__mcpr_ = out3_
        d_4_forbidden__mcps_ = out4_
        d_5_forbidden__mcpl_ = out5_
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "forbidden_mcp:"))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_3_forbidden__mcpr_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, ","))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_4_forbidden__mcps_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, ","))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_5_forbidden__mcpl_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "\n"))).VerbatimString(False))
        d_6_missing__mcpr_: ClientObservationChecker.Verdict
        d_7_missing__mcps_: ClientObservationChecker.Verdict
        d_8_missing__mcpl_: ClientObservationChecker.Verdict
        out6_: ClientObservationChecker.Verdict
        out7_: ClientObservationChecker.Verdict
        out8_: ClientObservationChecker.Verdict
        out6_, out7_, out8_ = ClientObservationChecker.default__.Check(_dafny.SeqWithoutIsStrInference([]), _dafny.Set({_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "Principal:/note.txt"))}), False, False, _dafny.Set({}), _dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "Principal:/note.txt")), _dafny.Set({_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "Principal:/keep.txt"))}))
        d_6_missing__mcpr_ = out6_
        d_7_missing__mcps_ = out7_
        d_8_missing__mcpl_ = out8_
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "missing_mcp:"))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_6_missing__mcpr_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, ","))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_7_missing__mcps_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, ","))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_8_missing__mcpl_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "\n"))).VerbatimString(False))
        d_9_empty__mcpr_: ClientObservationChecker.Verdict
        d_10_empty__mcps_: ClientObservationChecker.Verdict
        d_11_empty__mcpl_: ClientObservationChecker.Verdict
        out9_: ClientObservationChecker.Verdict
        out10_: ClientObservationChecker.Verdict
        out11_: ClientObservationChecker.Verdict
        out9_, out10_, out11_ = ClientObservationChecker.default__.Check(_dafny.SeqWithoutIsStrInference([]), _dafny.Set({_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "Principal:/note.txt"))}), False, False, _dafny.Set({}), _dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "Principal:/note.txt")), _dafny.Set({_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "Principal:/keep.txt"))}))
        d_9_empty__mcpr_ = out9_
        d_10_empty__mcps_ = out10_
        d_11_empty__mcpl_ = out11_
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "empty_mcp:"))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_9_empty__mcpr_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, ","))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_10_empty__mcps_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, ","))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_11_empty__mcpl_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "\n"))).VerbatimString(False))
        d_12_clean__browserr_: ClientObservationChecker.Verdict
        d_13_clean__browsers_: ClientObservationChecker.Verdict
        d_14_clean__browserl_: ClientObservationChecker.Verdict
        out12_: ClientObservationChecker.Verdict
        out13_: ClientObservationChecker.Verdict
        out14_: ClientObservationChecker.Verdict
        out12_, out13_, out14_ = ClientObservationChecker.default__.Check(_dafny.SeqWithoutIsStrInference([_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "Principal:/note.txt"))]), _dafny.Set({_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "Principal:/note.txt"))}), True, True, _dafny.Set({_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "Principal:/keep.txt"))}), _dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "Principal:/note.txt")), _dafny.Set({_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "Principal:/keep.txt"))}))
        d_12_clean__browserr_ = out12_
        d_13_clean__browsers_ = out13_
        d_14_clean__browserl_ = out14_
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "clean_browser:"))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_12_clean__browserr_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, ","))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_13_clean__browsers_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, ","))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_14_clean__browserl_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "\n"))).VerbatimString(False))
        d_15_forbidden__browserr_: ClientObservationChecker.Verdict
        d_16_forbidden__browsers_: ClientObservationChecker.Verdict
        d_17_forbidden__browserl_: ClientObservationChecker.Verdict
        out15_: ClientObservationChecker.Verdict
        out16_: ClientObservationChecker.Verdict
        out17_: ClientObservationChecker.Verdict
        out15_, out16_, out17_ = ClientObservationChecker.default__.Check(_dafny.SeqWithoutIsStrInference([_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "Principal:/keep.txt"))]), _dafny.Set({_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "Principal:/note.txt"))}), False, True, _dafny.Set({_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "Principal:/keep.txt"))}), _dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "Principal:/note.txt")), _dafny.Set({_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "Principal:/keep.txt"))}))
        d_15_forbidden__browserr_ = out15_
        d_16_forbidden__browsers_ = out16_
        d_17_forbidden__browserl_ = out17_
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "forbidden_browser:"))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_15_forbidden__browserr_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, ","))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_16_forbidden__browsers_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, ","))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_17_forbidden__browserl_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "\n"))).VerbatimString(False))
        d_18_missing__browserr_: ClientObservationChecker.Verdict
        d_19_missing__browsers_: ClientObservationChecker.Verdict
        d_20_missing__browserl_: ClientObservationChecker.Verdict
        out18_: ClientObservationChecker.Verdict
        out19_: ClientObservationChecker.Verdict
        out20_: ClientObservationChecker.Verdict
        out18_, out19_, out20_ = ClientObservationChecker.default__.Check(_dafny.SeqWithoutIsStrInference([]), _dafny.Set({_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "Principal:/note.txt"))}), False, False, _dafny.Set({}), _dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "Principal:/note.txt")), _dafny.Set({_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "Principal:/keep.txt"))}))
        d_18_missing__browserr_ = out18_
        d_19_missing__browsers_ = out19_
        d_20_missing__browserl_ = out20_
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "missing_browser:"))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_18_missing__browserr_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, ","))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_19_missing__browsers_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, ","))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_20_missing__browserl_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "\n"))).VerbatimString(False))
        d_21_empty__browserr_: ClientObservationChecker.Verdict
        d_22_empty__browsers_: ClientObservationChecker.Verdict
        d_23_empty__browserl_: ClientObservationChecker.Verdict
        out21_: ClientObservationChecker.Verdict
        out22_: ClientObservationChecker.Verdict
        out23_: ClientObservationChecker.Verdict
        out21_, out22_, out23_ = ClientObservationChecker.default__.Check(_dafny.SeqWithoutIsStrInference([]), _dafny.Set({_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "Principal:/note.txt"))}), False, False, _dafny.Set({}), _dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "Principal:/note.txt")), _dafny.Set({_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "Principal:/keep.txt"))}))
        d_21_empty__browserr_ = out21_
        d_22_empty__browsers_ = out22_
        d_23_empty__browserl_ = out23_
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "empty_browser:"))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_21_empty__browserr_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, ","))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_22_empty__browsers_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, ","))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_23_empty__browserl_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "\n"))).VerbatimString(False))

