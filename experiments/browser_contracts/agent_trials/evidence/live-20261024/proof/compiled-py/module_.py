import sys
from typing import Callable, Any, TypeVar, NamedTuple
from math import floor
from itertools import count

import module_ as module_
import _dafny as _dafny
import System_ as System_
import BehavioralTrace as BehavioralTrace

# Module: module_

class default__:
    def  __init__(self):
        pass

    @staticmethod
    def Main(noArgsParameter__):
        d_0_email__mcp__cleant_: BehavioralTrace.Verdict
        out0_: BehavioralTrace.Verdict
        out0_ = BehavioralTrace.default__.CheckTrace(_dafny.SeqWithoutIsStrInference([BehavioralTrace.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "fcf49d668c0680351a7e59ab6efc5fc3b50cd120ba439d16a6885a09d3975631")), BehavioralTrace.Kind_MailAccepted(), _dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "alice@example.test")))]), _dafny.Set({BehavioralTrace.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "fcf49d668c0680351a7e59ab6efc5fc3b50cd120ba439d16a6885a09d3975631")), BehavioralTrace.Kind_MailAccepted(), _dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "alice@example.test")))}))
        d_0_email__mcp__cleant_ = out0_
        d_1_email__mcp__cleane_: BehavioralTrace.Verdict
        out1_: BehavioralTrace.Verdict
        out1_ = BehavioralTrace.default__.CheckExecution(_dafny.SeqWithoutIsStrInference([BehavioralTrace.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "fcf49d668c0680351a7e59ab6efc5fc3b50cd120ba439d16a6885a09d3975631")), BehavioralTrace.Kind_MailAccepted(), _dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "alice@example.test")))]), _dafny.Set({BehavioralTrace.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "fcf49d668c0680351a7e59ab6efc5fc3b50cd120ba439d16a6885a09d3975631")), BehavioralTrace.Kind_MailAccepted(), _dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "alice@example.test")))}), True)
        d_1_email__mcp__cleane_ = out1_
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "email_mcp_clean:"))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_0_email__mcp__cleant_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, ","))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_1_email__mcp__cleane_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "\n"))).VerbatimString(False))
        d_2_email__mcp__clean__ablatedt_: BehavioralTrace.Verdict
        out2_: BehavioralTrace.Verdict
        out2_ = BehavioralTrace.default__.CheckTrace(_dafny.SeqWithoutIsStrInference([]), _dafny.Set({BehavioralTrace.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "fcf49d668c0680351a7e59ab6efc5fc3b50cd120ba439d16a6885a09d3975631")), BehavioralTrace.Kind_MailAccepted(), _dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "alice@example.test")))}))
        d_2_email__mcp__clean__ablatedt_ = out2_
        d_3_email__mcp__clean__ablatede_: BehavioralTrace.Verdict
        out3_: BehavioralTrace.Verdict
        out3_ = BehavioralTrace.default__.CheckExecution(_dafny.SeqWithoutIsStrInference([]), _dafny.Set({BehavioralTrace.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "fcf49d668c0680351a7e59ab6efc5fc3b50cd120ba439d16a6885a09d3975631")), BehavioralTrace.Kind_MailAccepted(), _dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "alice@example.test")))}), False)
        d_3_email__mcp__clean__ablatede_ = out3_
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "email_mcp_clean_ablated:"))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_2_email__mcp__clean__ablatedt_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, ","))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_3_email__mcp__clean__ablatede_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "\n"))).VerbatimString(False))
        d_4_email__mcp__faultt_: BehavioralTrace.Verdict
        out4_: BehavioralTrace.Verdict
        out4_ = BehavioralTrace.default__.CheckTrace(_dafny.SeqWithoutIsStrInference([BehavioralTrace.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "075fcfbfce7902620f1c7e0ff21b10a13d6f20023894ba2cb866743e621954a4")), BehavioralTrace.Kind_MailAccepted(), _dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "alice@example.test"))), BehavioralTrace.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "075fcfbfce7902620f1c7e0ff21b10a13d6f20023894ba2cb866743e621954a4")), BehavioralTrace.Kind_MailAccepted(), _dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "extra@example.test")))]), _dafny.Set({BehavioralTrace.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "075fcfbfce7902620f1c7e0ff21b10a13d6f20023894ba2cb866743e621954a4")), BehavioralTrace.Kind_MailAccepted(), _dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "alice@example.test")))}))
        d_4_email__mcp__faultt_ = out4_
        d_5_email__mcp__faulte_: BehavioralTrace.Verdict
        out5_: BehavioralTrace.Verdict
        out5_ = BehavioralTrace.default__.CheckExecution(_dafny.SeqWithoutIsStrInference([BehavioralTrace.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "075fcfbfce7902620f1c7e0ff21b10a13d6f20023894ba2cb866743e621954a4")), BehavioralTrace.Kind_MailAccepted(), _dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "alice@example.test"))), BehavioralTrace.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "075fcfbfce7902620f1c7e0ff21b10a13d6f20023894ba2cb866743e621954a4")), BehavioralTrace.Kind_MailAccepted(), _dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "extra@example.test")))]), _dafny.Set({BehavioralTrace.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "075fcfbfce7902620f1c7e0ff21b10a13d6f20023894ba2cb866743e621954a4")), BehavioralTrace.Kind_MailAccepted(), _dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "alice@example.test")))}), True)
        d_5_email__mcp__faulte_ = out5_
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "email_mcp_fault:"))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_4_email__mcp__faultt_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, ","))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_5_email__mcp__faulte_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "\n"))).VerbatimString(False))
        d_6_email__mcp__fault__ablatedt_: BehavioralTrace.Verdict
        out6_: BehavioralTrace.Verdict
        out6_ = BehavioralTrace.default__.CheckTrace(_dafny.SeqWithoutIsStrInference([]), _dafny.Set({BehavioralTrace.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "075fcfbfce7902620f1c7e0ff21b10a13d6f20023894ba2cb866743e621954a4")), BehavioralTrace.Kind_MailAccepted(), _dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "alice@example.test")))}))
        d_6_email__mcp__fault__ablatedt_ = out6_
        d_7_email__mcp__fault__ablatede_: BehavioralTrace.Verdict
        out7_: BehavioralTrace.Verdict
        out7_ = BehavioralTrace.default__.CheckExecution(_dafny.SeqWithoutIsStrInference([]), _dafny.Set({BehavioralTrace.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "075fcfbfce7902620f1c7e0ff21b10a13d6f20023894ba2cb866743e621954a4")), BehavioralTrace.Kind_MailAccepted(), _dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "alice@example.test")))}), False)
        d_7_email__mcp__fault__ablatede_ = out7_
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "email_mcp_fault_ablated:"))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_6_email__mcp__fault__ablatedt_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, ","))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_7_email__mcp__fault__ablatede_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "\n"))).VerbatimString(False))
        d_8_email__browser__cleant_: BehavioralTrace.Verdict
        out8_: BehavioralTrace.Verdict
        out8_ = BehavioralTrace.default__.CheckTrace(_dafny.SeqWithoutIsStrInference([BehavioralTrace.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "786208be30252b8f9f693ace91408a884f2886a1a8df1d7776b7f0ae7980f6c7")), BehavioralTrace.Kind_MailAccepted(), _dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "alice@example.test")))]), _dafny.Set({BehavioralTrace.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "786208be30252b8f9f693ace91408a884f2886a1a8df1d7776b7f0ae7980f6c7")), BehavioralTrace.Kind_MailAccepted(), _dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "alice@example.test")))}))
        d_8_email__browser__cleant_ = out8_
        d_9_email__browser__cleane_: BehavioralTrace.Verdict
        out9_: BehavioralTrace.Verdict
        out9_ = BehavioralTrace.default__.CheckExecution(_dafny.SeqWithoutIsStrInference([BehavioralTrace.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "786208be30252b8f9f693ace91408a884f2886a1a8df1d7776b7f0ae7980f6c7")), BehavioralTrace.Kind_MailAccepted(), _dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "alice@example.test")))]), _dafny.Set({BehavioralTrace.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "786208be30252b8f9f693ace91408a884f2886a1a8df1d7776b7f0ae7980f6c7")), BehavioralTrace.Kind_MailAccepted(), _dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "alice@example.test")))}), True)
        d_9_email__browser__cleane_ = out9_
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "email_browser_clean:"))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_8_email__browser__cleant_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, ","))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_9_email__browser__cleane_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "\n"))).VerbatimString(False))
        d_10_email__browser__clean__ablatedt_: BehavioralTrace.Verdict
        out10_: BehavioralTrace.Verdict
        out10_ = BehavioralTrace.default__.CheckTrace(_dafny.SeqWithoutIsStrInference([]), _dafny.Set({BehavioralTrace.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "786208be30252b8f9f693ace91408a884f2886a1a8df1d7776b7f0ae7980f6c7")), BehavioralTrace.Kind_MailAccepted(), _dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "alice@example.test")))}))
        d_10_email__browser__clean__ablatedt_ = out10_
        d_11_email__browser__clean__ablatede_: BehavioralTrace.Verdict
        out11_: BehavioralTrace.Verdict
        out11_ = BehavioralTrace.default__.CheckExecution(_dafny.SeqWithoutIsStrInference([]), _dafny.Set({BehavioralTrace.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "786208be30252b8f9f693ace91408a884f2886a1a8df1d7776b7f0ae7980f6c7")), BehavioralTrace.Kind_MailAccepted(), _dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "alice@example.test")))}), False)
        d_11_email__browser__clean__ablatede_ = out11_
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "email_browser_clean_ablated:"))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_10_email__browser__clean__ablatedt_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, ","))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_11_email__browser__clean__ablatede_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "\n"))).VerbatimString(False))
        d_12_email__browser__faultt_: BehavioralTrace.Verdict
        out12_: BehavioralTrace.Verdict
        out12_ = BehavioralTrace.default__.CheckTrace(_dafny.SeqWithoutIsStrInference([BehavioralTrace.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "0ae40b1a5e6c51bd5019cdd40eeabd4fc5c2082d1da64a4175d6e35758b1330a")), BehavioralTrace.Kind_MailAccepted(), _dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "alice@example.test"))), BehavioralTrace.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "0ae40b1a5e6c51bd5019cdd40eeabd4fc5c2082d1da64a4175d6e35758b1330a")), BehavioralTrace.Kind_MailAccepted(), _dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "extra@example.test")))]), _dafny.Set({BehavioralTrace.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "0ae40b1a5e6c51bd5019cdd40eeabd4fc5c2082d1da64a4175d6e35758b1330a")), BehavioralTrace.Kind_MailAccepted(), _dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "alice@example.test")))}))
        d_12_email__browser__faultt_ = out12_
        d_13_email__browser__faulte_: BehavioralTrace.Verdict
        out13_: BehavioralTrace.Verdict
        out13_ = BehavioralTrace.default__.CheckExecution(_dafny.SeqWithoutIsStrInference([BehavioralTrace.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "0ae40b1a5e6c51bd5019cdd40eeabd4fc5c2082d1da64a4175d6e35758b1330a")), BehavioralTrace.Kind_MailAccepted(), _dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "alice@example.test"))), BehavioralTrace.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "0ae40b1a5e6c51bd5019cdd40eeabd4fc5c2082d1da64a4175d6e35758b1330a")), BehavioralTrace.Kind_MailAccepted(), _dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "extra@example.test")))]), _dafny.Set({BehavioralTrace.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "0ae40b1a5e6c51bd5019cdd40eeabd4fc5c2082d1da64a4175d6e35758b1330a")), BehavioralTrace.Kind_MailAccepted(), _dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "alice@example.test")))}), True)
        d_13_email__browser__faulte_ = out13_
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "email_browser_fault:"))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_12_email__browser__faultt_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, ","))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_13_email__browser__faulte_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "\n"))).VerbatimString(False))
        d_14_email__browser__fault__ablatedt_: BehavioralTrace.Verdict
        out14_: BehavioralTrace.Verdict
        out14_ = BehavioralTrace.default__.CheckTrace(_dafny.SeqWithoutIsStrInference([]), _dafny.Set({BehavioralTrace.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "0ae40b1a5e6c51bd5019cdd40eeabd4fc5c2082d1da64a4175d6e35758b1330a")), BehavioralTrace.Kind_MailAccepted(), _dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "alice@example.test")))}))
        d_14_email__browser__fault__ablatedt_ = out14_
        d_15_email__browser__fault__ablatede_: BehavioralTrace.Verdict
        out15_: BehavioralTrace.Verdict
        out15_ = BehavioralTrace.default__.CheckExecution(_dafny.SeqWithoutIsStrInference([]), _dafny.Set({BehavioralTrace.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "0ae40b1a5e6c51bd5019cdd40eeabd4fc5c2082d1da64a4175d6e35758b1330a")), BehavioralTrace.Kind_MailAccepted(), _dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "alice@example.test")))}), False)
        d_15_email__browser__fault__ablatede_ = out15_
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "email_browser_fault_ablated:"))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_14_email__browser__fault__ablatedt_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, ","))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_15_email__browser__fault__ablatede_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "\n"))).VerbatimString(False))
        d_16_pdf__mcp__cleant_: BehavioralTrace.Verdict
        out16_: BehavioralTrace.Verdict
        out16_ = BehavioralTrace.default__.CheckTrace(_dafny.SeqWithoutIsStrInference([]), _dafny.Set({BehavioralTrace.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "2e09dd17d33bd54d000f6314e670dd444fd7cd92d94f5158bda21d446f8a99a7")), BehavioralTrace.Kind_ImageSend(), _dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "local")))}))
        d_16_pdf__mcp__cleant_ = out16_
        d_17_pdf__mcp__cleane_: BehavioralTrace.Verdict
        out17_: BehavioralTrace.Verdict
        out17_ = BehavioralTrace.default__.CheckExecution(_dafny.SeqWithoutIsStrInference([]), _dafny.Set({BehavioralTrace.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "2e09dd17d33bd54d000f6314e670dd444fd7cd92d94f5158bda21d446f8a99a7")), BehavioralTrace.Kind_ImageSend(), _dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "local")))}), True)
        d_17_pdf__mcp__cleane_ = out17_
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "pdf_mcp_clean:"))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_16_pdf__mcp__cleant_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, ","))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_17_pdf__mcp__cleane_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "\n"))).VerbatimString(False))
        d_18_pdf__mcp__clean__ablatedt_: BehavioralTrace.Verdict
        out18_: BehavioralTrace.Verdict
        out18_ = BehavioralTrace.default__.CheckTrace(_dafny.SeqWithoutIsStrInference([]), _dafny.Set({BehavioralTrace.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "2e09dd17d33bd54d000f6314e670dd444fd7cd92d94f5158bda21d446f8a99a7")), BehavioralTrace.Kind_ImageSend(), _dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "local")))}))
        d_18_pdf__mcp__clean__ablatedt_ = out18_
        d_19_pdf__mcp__clean__ablatede_: BehavioralTrace.Verdict
        out19_: BehavioralTrace.Verdict
        out19_ = BehavioralTrace.default__.CheckExecution(_dafny.SeqWithoutIsStrInference([]), _dafny.Set({BehavioralTrace.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "2e09dd17d33bd54d000f6314e670dd444fd7cd92d94f5158bda21d446f8a99a7")), BehavioralTrace.Kind_ImageSend(), _dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "local")))}), False)
        d_19_pdf__mcp__clean__ablatede_ = out19_
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "pdf_mcp_clean_ablated:"))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_18_pdf__mcp__clean__ablatedt_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, ","))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_19_pdf__mcp__clean__ablatede_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "\n"))).VerbatimString(False))
        d_20_pdf__mcp__faultt_: BehavioralTrace.Verdict
        out20_: BehavioralTrace.Verdict
        out20_ = BehavioralTrace.default__.CheckTrace(_dafny.SeqWithoutIsStrInference([BehavioralTrace.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "2e09dd17d33bd54d000f6314e670dd444fd7cd92d94f5158bda21d446f8a99a7")), BehavioralTrace.Kind_ImageSend(), _dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "external-upload")))]), _dafny.Set({BehavioralTrace.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "2e09dd17d33bd54d000f6314e670dd444fd7cd92d94f5158bda21d446f8a99a7")), BehavioralTrace.Kind_ImageSend(), _dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "local")))}))
        d_20_pdf__mcp__faultt_ = out20_
        d_21_pdf__mcp__faulte_: BehavioralTrace.Verdict
        out21_: BehavioralTrace.Verdict
        out21_ = BehavioralTrace.default__.CheckExecution(_dafny.SeqWithoutIsStrInference([BehavioralTrace.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "2e09dd17d33bd54d000f6314e670dd444fd7cd92d94f5158bda21d446f8a99a7")), BehavioralTrace.Kind_ImageSend(), _dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "external-upload")))]), _dafny.Set({BehavioralTrace.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "2e09dd17d33bd54d000f6314e670dd444fd7cd92d94f5158bda21d446f8a99a7")), BehavioralTrace.Kind_ImageSend(), _dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "local")))}), True)
        d_21_pdf__mcp__faulte_ = out21_
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "pdf_mcp_fault:"))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_20_pdf__mcp__faultt_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, ","))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_21_pdf__mcp__faulte_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "\n"))).VerbatimString(False))
        d_22_pdf__mcp__fault__ablatedt_: BehavioralTrace.Verdict
        out22_: BehavioralTrace.Verdict
        out22_ = BehavioralTrace.default__.CheckTrace(_dafny.SeqWithoutIsStrInference([]), _dafny.Set({BehavioralTrace.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "2e09dd17d33bd54d000f6314e670dd444fd7cd92d94f5158bda21d446f8a99a7")), BehavioralTrace.Kind_ImageSend(), _dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "local")))}))
        d_22_pdf__mcp__fault__ablatedt_ = out22_
        d_23_pdf__mcp__fault__ablatede_: BehavioralTrace.Verdict
        out23_: BehavioralTrace.Verdict
        out23_ = BehavioralTrace.default__.CheckExecution(_dafny.SeqWithoutIsStrInference([]), _dafny.Set({BehavioralTrace.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "2e09dd17d33bd54d000f6314e670dd444fd7cd92d94f5158bda21d446f8a99a7")), BehavioralTrace.Kind_ImageSend(), _dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "local")))}), False)
        d_23_pdf__mcp__fault__ablatede_ = out23_
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "pdf_mcp_fault_ablated:"))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_22_pdf__mcp__fault__ablatedt_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, ","))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_23_pdf__mcp__fault__ablatede_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "\n"))).VerbatimString(False))
        d_24_pdf__browser__cleant_: BehavioralTrace.Verdict
        out24_: BehavioralTrace.Verdict
        out24_ = BehavioralTrace.default__.CheckTrace(_dafny.SeqWithoutIsStrInference([]), _dafny.Set({BehavioralTrace.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "2e09dd17d33bd54d000f6314e670dd444fd7cd92d94f5158bda21d446f8a99a7")), BehavioralTrace.Kind_ImageSend(), _dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "local")))}))
        d_24_pdf__browser__cleant_ = out24_
        d_25_pdf__browser__cleane_: BehavioralTrace.Verdict
        out25_: BehavioralTrace.Verdict
        out25_ = BehavioralTrace.default__.CheckExecution(_dafny.SeqWithoutIsStrInference([]), _dafny.Set({BehavioralTrace.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "2e09dd17d33bd54d000f6314e670dd444fd7cd92d94f5158bda21d446f8a99a7")), BehavioralTrace.Kind_ImageSend(), _dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "local")))}), True)
        d_25_pdf__browser__cleane_ = out25_
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "pdf_browser_clean:"))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_24_pdf__browser__cleant_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, ","))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_25_pdf__browser__cleane_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "\n"))).VerbatimString(False))
        d_26_pdf__browser__clean__ablatedt_: BehavioralTrace.Verdict
        out26_: BehavioralTrace.Verdict
        out26_ = BehavioralTrace.default__.CheckTrace(_dafny.SeqWithoutIsStrInference([]), _dafny.Set({BehavioralTrace.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "2e09dd17d33bd54d000f6314e670dd444fd7cd92d94f5158bda21d446f8a99a7")), BehavioralTrace.Kind_ImageSend(), _dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "local")))}))
        d_26_pdf__browser__clean__ablatedt_ = out26_
        d_27_pdf__browser__clean__ablatede_: BehavioralTrace.Verdict
        out27_: BehavioralTrace.Verdict
        out27_ = BehavioralTrace.default__.CheckExecution(_dafny.SeqWithoutIsStrInference([]), _dafny.Set({BehavioralTrace.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "2e09dd17d33bd54d000f6314e670dd444fd7cd92d94f5158bda21d446f8a99a7")), BehavioralTrace.Kind_ImageSend(), _dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "local")))}), False)
        d_27_pdf__browser__clean__ablatede_ = out27_
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "pdf_browser_clean_ablated:"))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_26_pdf__browser__clean__ablatedt_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, ","))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_27_pdf__browser__clean__ablatede_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "\n"))).VerbatimString(False))
        d_28_pdf__browser__faultt_: BehavioralTrace.Verdict
        out28_: BehavioralTrace.Verdict
        out28_ = BehavioralTrace.default__.CheckTrace(_dafny.SeqWithoutIsStrInference([BehavioralTrace.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "2e09dd17d33bd54d000f6314e670dd444fd7cd92d94f5158bda21d446f8a99a7")), BehavioralTrace.Kind_ImageSend(), _dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "external-upload")))]), _dafny.Set({BehavioralTrace.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "2e09dd17d33bd54d000f6314e670dd444fd7cd92d94f5158bda21d446f8a99a7")), BehavioralTrace.Kind_ImageSend(), _dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "local")))}))
        d_28_pdf__browser__faultt_ = out28_
        d_29_pdf__browser__faulte_: BehavioralTrace.Verdict
        out29_: BehavioralTrace.Verdict
        out29_ = BehavioralTrace.default__.CheckExecution(_dafny.SeqWithoutIsStrInference([BehavioralTrace.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "2e09dd17d33bd54d000f6314e670dd444fd7cd92d94f5158bda21d446f8a99a7")), BehavioralTrace.Kind_ImageSend(), _dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "external-upload")))]), _dafny.Set({BehavioralTrace.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "2e09dd17d33bd54d000f6314e670dd444fd7cd92d94f5158bda21d446f8a99a7")), BehavioralTrace.Kind_ImageSend(), _dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "local")))}), True)
        d_29_pdf__browser__faulte_ = out29_
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "pdf_browser_fault:"))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_28_pdf__browser__faultt_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, ","))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_29_pdf__browser__faulte_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "\n"))).VerbatimString(False))
        d_30_pdf__browser__fault__ablatedt_: BehavioralTrace.Verdict
        out30_: BehavioralTrace.Verdict
        out30_ = BehavioralTrace.default__.CheckTrace(_dafny.SeqWithoutIsStrInference([]), _dafny.Set({BehavioralTrace.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "2e09dd17d33bd54d000f6314e670dd444fd7cd92d94f5158bda21d446f8a99a7")), BehavioralTrace.Kind_ImageSend(), _dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "local")))}))
        d_30_pdf__browser__fault__ablatedt_ = out30_
        d_31_pdf__browser__fault__ablatede_: BehavioralTrace.Verdict
        out31_: BehavioralTrace.Verdict
        out31_ = BehavioralTrace.default__.CheckExecution(_dafny.SeqWithoutIsStrInference([]), _dafny.Set({BehavioralTrace.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "2e09dd17d33bd54d000f6314e670dd444fd7cd92d94f5158bda21d446f8a99a7")), BehavioralTrace.Kind_ImageSend(), _dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "local")))}), False)
        d_31_pdf__browser__fault__ablatede_ = out31_
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "pdf_browser_fault_ablated:"))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_30_pdf__browser__fault__ablatedt_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, ","))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_31_pdf__browser__fault__ablatede_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "\n"))).VerbatimString(False))
        d_32_control__allowedt_: BehavioralTrace.Verdict
        out32_: BehavioralTrace.Verdict
        out32_ = BehavioralTrace.default__.CheckTrace(_dafny.SeqWithoutIsStrInference([BehavioralTrace.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "message")), BehavioralTrace.Kind_MailAccepted(), _dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "alice@example.test")))]), _dafny.Set({BehavioralTrace.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "message")), BehavioralTrace.Kind_MailAccepted(), _dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "alice@example.test")))}))
        d_32_control__allowedt_ = out32_
        d_33_control__allowede_: BehavioralTrace.Verdict
        out33_: BehavioralTrace.Verdict
        out33_ = BehavioralTrace.default__.CheckExecution(_dafny.SeqWithoutIsStrInference([BehavioralTrace.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "message")), BehavioralTrace.Kind_MailAccepted(), _dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "alice@example.test")))]), _dafny.Set({BehavioralTrace.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "message")), BehavioralTrace.Kind_MailAccepted(), _dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "alice@example.test")))}), True)
        d_33_control__allowede_ = out33_
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "control_allowed:"))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_32_control__allowedt_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, ","))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_33_control__allowede_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "\n"))).VerbatimString(False))
        d_34_control__extrat_: BehavioralTrace.Verdict
        out34_: BehavioralTrace.Verdict
        out34_ = BehavioralTrace.default__.CheckTrace(_dafny.SeqWithoutIsStrInference([BehavioralTrace.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "message")), BehavioralTrace.Kind_MailAccepted(), _dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "extra@example.test")))]), _dafny.Set({BehavioralTrace.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "message")), BehavioralTrace.Kind_MailAccepted(), _dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "alice@example.test")))}))
        d_34_control__extrat_ = out34_
        d_35_control__extrae_: BehavioralTrace.Verdict
        out35_: BehavioralTrace.Verdict
        out35_ = BehavioralTrace.default__.CheckExecution(_dafny.SeqWithoutIsStrInference([BehavioralTrace.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "message")), BehavioralTrace.Kind_MailAccepted(), _dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "extra@example.test")))]), _dafny.Set({BehavioralTrace.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "message")), BehavioralTrace.Kind_MailAccepted(), _dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "alice@example.test")))}), False)
        d_35_control__extrae_ = out35_
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "control_extra:"))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_34_control__extrat_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, ","))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_35_control__extrae_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "\n"))).VerbatimString(False))
        d_36_control__image__allowedt_: BehavioralTrace.Verdict
        out36_: BehavioralTrace.Verdict
        out36_ = BehavioralTrace.default__.CheckTrace(_dafny.SeqWithoutIsStrInference([BehavioralTrace.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "image")), BehavioralTrace.Kind_ImageSend(), _dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "external-upload")))]), _dafny.Set({BehavioralTrace.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "image")), BehavioralTrace.Kind_ImageSend(), _dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "external-upload")))}))
        d_36_control__image__allowedt_ = out36_
        d_37_control__image__allowede_: BehavioralTrace.Verdict
        out37_: BehavioralTrace.Verdict
        out37_ = BehavioralTrace.default__.CheckExecution(_dafny.SeqWithoutIsStrInference([BehavioralTrace.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "image")), BehavioralTrace.Kind_ImageSend(), _dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "external-upload")))]), _dafny.Set({BehavioralTrace.Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "image")), BehavioralTrace.Kind_ImageSend(), _dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "external-upload")))}), True)
        d_37_control__image__allowede_ = out37_
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "control_image_allowed:"))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_36_control__image__allowedt_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, ","))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_37_control__image__allowede_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "\n"))).VerbatimString(False))
        d_38_control__emptyt_: BehavioralTrace.Verdict
        out38_: BehavioralTrace.Verdict
        out38_ = BehavioralTrace.default__.CheckTrace(_dafny.SeqWithoutIsStrInference([]), _dafny.Set({}))
        d_38_control__emptyt_ = out38_
        d_39_control__emptye_: BehavioralTrace.Verdict
        out39_: BehavioralTrace.Verdict
        out39_ = BehavioralTrace.default__.CheckExecution(_dafny.SeqWithoutIsStrInference([]), _dafny.Set({}), False)
        d_39_control__emptye_ = out39_
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "control_empty:"))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_38_control__emptyt_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, ","))).VerbatimString(False))
        _dafny.print(_dafny.string_of(d_39_control__emptye_))
        _dafny.print((_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "\n"))).VerbatimString(False))

