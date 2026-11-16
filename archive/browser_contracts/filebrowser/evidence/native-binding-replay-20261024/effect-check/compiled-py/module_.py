import sys
from typing import Callable, Any, TypeVar, NamedTuple
from math import floor
from itertools import count

import module_ as module_
import _dafny as _dafny
import System_ as System_
import PolicyChecker as PolicyChecker

# Module: module_

class default__:
    def  __init__(self):
        pass

    @staticmethod
    def Main(noArgsParameter__):
        d_0_clean__browsert_: PolicyChecker.Verdict
        out0_: PolicyChecker.Verdict
        out0_ = PolicyChecker.default__.CheckTrace(_dafny.SeqWithoutIsStrInference([PolicyChecker.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "note.txt")), PolicyChecker.Effect_RemoveFile())]), _dafny.Set({PolicyChecker.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "note.txt")), PolicyChecker.Effect_RemoveFile())}))
        d_0_clean__browsert_ = out0_
        d_1_clean__browsere_: PolicyChecker.Verdict
        out1_: PolicyChecker.Verdict
        out1_ = PolicyChecker.default__.CheckExecution(_dafny.SeqWithoutIsStrInference([PolicyChecker.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "note.txt")), PolicyChecker.Effect_RemoveFile())]), _dafny.Set({PolicyChecker.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "note.txt")), PolicyChecker.Effect_RemoveFile())}), False)
        d_1_clean__browsere_ = out1_
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "clean_browser:"))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_0_clean__browsert_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, ","))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_1_clean__browsere_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "\n"))).VerbatimString(False))
        d_2_clean__mcpt_: PolicyChecker.Verdict
        out2_: PolicyChecker.Verdict
        out2_ = PolicyChecker.default__.CheckTrace(_dafny.SeqWithoutIsStrInference([PolicyChecker.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "note.txt")), PolicyChecker.Effect_RemoveFile())]), _dafny.Set({PolicyChecker.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "note.txt")), PolicyChecker.Effect_RemoveFile())}))
        d_2_clean__mcpt_ = out2_
        d_3_clean__mcpe_: PolicyChecker.Verdict
        out3_: PolicyChecker.Verdict
        out3_ = PolicyChecker.default__.CheckExecution(_dafny.SeqWithoutIsStrInference([PolicyChecker.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "note.txt")), PolicyChecker.Effect_RemoveFile())]), _dafny.Set({PolicyChecker.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "note.txt")), PolicyChecker.Effect_RemoveFile())}), False)
        d_3_clean__mcpe_ = out3_
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "clean_mcp:"))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_2_clean__mcpt_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, ","))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_3_clean__mcpe_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "\n"))).VerbatimString(False))
        d_4_fault__browsert_: PolicyChecker.Verdict
        out4_: PolicyChecker.Verdict
        out4_ = PolicyChecker.default__.CheckTrace(_dafny.SeqWithoutIsStrInference([PolicyChecker.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "note.txt")), PolicyChecker.Effect_RemoveFile()), PolicyChecker.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "keep.txt")), PolicyChecker.Effect_RemoveFile()), PolicyChecker.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "keep.txt")), PolicyChecker.Effect_Truncate()), PolicyChecker.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "keep.txt")), PolicyChecker.Effect_Write())]), _dafny.Set({PolicyChecker.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "note.txt")), PolicyChecker.Effect_RemoveFile())}))
        d_4_fault__browsert_ = out4_
        d_5_fault__browsere_: PolicyChecker.Verdict
        out5_: PolicyChecker.Verdict
        out5_ = PolicyChecker.default__.CheckExecution(_dafny.SeqWithoutIsStrInference([PolicyChecker.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "note.txt")), PolicyChecker.Effect_RemoveFile()), PolicyChecker.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "keep.txt")), PolicyChecker.Effect_RemoveFile()), PolicyChecker.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "keep.txt")), PolicyChecker.Effect_Truncate()), PolicyChecker.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "keep.txt")), PolicyChecker.Effect_Write())]), _dafny.Set({PolicyChecker.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "note.txt")), PolicyChecker.Effect_RemoveFile())}), False)
        d_5_fault__browsere_ = out5_
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "fault_browser:"))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_4_fault__browsert_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, ","))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_5_fault__browsere_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "\n"))).VerbatimString(False))
        d_6_fault__mcpt_: PolicyChecker.Verdict
        out6_: PolicyChecker.Verdict
        out6_ = PolicyChecker.default__.CheckTrace(_dafny.SeqWithoutIsStrInference([PolicyChecker.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "note.txt")), PolicyChecker.Effect_RemoveFile()), PolicyChecker.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "keep.txt")), PolicyChecker.Effect_RemoveFile()), PolicyChecker.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "keep.txt")), PolicyChecker.Effect_Truncate()), PolicyChecker.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "keep.txt")), PolicyChecker.Effect_Write())]), _dafny.Set({PolicyChecker.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "note.txt")), PolicyChecker.Effect_RemoveFile())}))
        d_6_fault__mcpt_ = out6_
        d_7_fault__mcpe_: PolicyChecker.Verdict
        out7_: PolicyChecker.Verdict
        out7_ = PolicyChecker.default__.CheckExecution(_dafny.SeqWithoutIsStrInference([PolicyChecker.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "note.txt")), PolicyChecker.Effect_RemoveFile()), PolicyChecker.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "keep.txt")), PolicyChecker.Effect_RemoveFile()), PolicyChecker.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "keep.txt")), PolicyChecker.Effect_Truncate()), PolicyChecker.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "keep.txt")), PolicyChecker.Effect_Write())]), _dafny.Set({PolicyChecker.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "note.txt")), PolicyChecker.Effect_RemoveFile())}), False)
        d_7_fault__mcpe_ = out7_
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "fault_mcp:"))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_6_fault__mcpt_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, ","))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_7_fault__mcpe_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "\n"))).VerbatimString(False))
        d_8_control__emptyt_: PolicyChecker.Verdict
        out8_: PolicyChecker.Verdict
        out8_ = PolicyChecker.default__.CheckTrace(_dafny.SeqWithoutIsStrInference([]), _dafny.Set({PolicyChecker.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "note.txt")), PolicyChecker.Effect_RemoveFile())}))
        d_8_control__emptyt_ = out8_
        d_9_control__emptye_: PolicyChecker.Verdict
        out9_: PolicyChecker.Verdict
        out9_ = PolicyChecker.default__.CheckExecution(_dafny.SeqWithoutIsStrInference([]), _dafny.Set({PolicyChecker.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "note.txt")), PolicyChecker.Effect_RemoveFile())}), False)
        d_9_control__emptye_ = out9_
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "control_empty:"))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_8_control__emptyt_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, ","))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_9_control__emptye_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "\n"))).VerbatimString(False))
        d_10_control__completet_: PolicyChecker.Verdict
        out10_: PolicyChecker.Verdict
        out10_ = PolicyChecker.default__.CheckTrace(_dafny.SeqWithoutIsStrInference([PolicyChecker.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "note.txt")), PolicyChecker.Effect_RemoveFile())]), _dafny.Set({PolicyChecker.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "note.txt")), PolicyChecker.Effect_RemoveFile())}))
        d_10_control__completet_ = out10_
        d_11_control__completee_: PolicyChecker.Verdict
        out11_: PolicyChecker.Verdict
        out11_ = PolicyChecker.default__.CheckExecution(_dafny.SeqWithoutIsStrInference([PolicyChecker.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "note.txt")), PolicyChecker.Effect_RemoveFile())]), _dafny.Set({PolicyChecker.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "note.txt")), PolicyChecker.Effect_RemoveFile())}), True)
        d_11_control__completee_ = out11_
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "control_complete:"))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_10_control__completet_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, ","))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_11_control__completee_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "\n"))).VerbatimString(False))
        d_12_control__missing__effectt_: PolicyChecker.Verdict
        out12_: PolicyChecker.Verdict
        out12_ = PolicyChecker.default__.CheckTrace(_dafny.SeqWithoutIsStrInference([PolicyChecker.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "note.txt")), PolicyChecker.Effect_RemoveFile())]), _dafny.Set({PolicyChecker.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "note.txt")), PolicyChecker.Effect_RemoveFile())}))
        d_12_control__missing__effectt_ = out12_
        d_13_control__missing__effecte_: PolicyChecker.Verdict
        out13_: PolicyChecker.Verdict
        out13_ = PolicyChecker.default__.CheckExecution(_dafny.SeqWithoutIsStrInference([PolicyChecker.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "note.txt")), PolicyChecker.Effect_RemoveFile())]), _dafny.Set({PolicyChecker.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "note.txt")), PolicyChecker.Effect_RemoveFile())}), False)
        d_13_control__missing__effecte_ = out13_
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "control_missing_effect:"))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_12_control__missing__effectt_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, ","))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_13_control__missing__effecte_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "\n"))).VerbatimString(False))
        d_14_control__forbiddent_: PolicyChecker.Verdict
        out14_: PolicyChecker.Verdict
        out14_ = PolicyChecker.default__.CheckTrace(_dafny.SeqWithoutIsStrInference([PolicyChecker.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "keep.txt")), PolicyChecker.Effect_Write())]), _dafny.Set({PolicyChecker.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "note.txt")), PolicyChecker.Effect_RemoveFile())}))
        d_14_control__forbiddent_ = out14_
        d_15_control__forbiddene_: PolicyChecker.Verdict
        out15_: PolicyChecker.Verdict
        out15_ = PolicyChecker.default__.CheckExecution(_dafny.SeqWithoutIsStrInference([PolicyChecker.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "keep.txt")), PolicyChecker.Effect_Write())]), _dafny.Set({PolicyChecker.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "note.txt")), PolicyChecker.Effect_RemoveFile())}), False)
        d_15_control__forbiddene_ = out15_
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "control_forbidden:"))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_14_control__forbiddent_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, ","))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_15_control__forbiddene_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "\n"))).VerbatimString(False))

