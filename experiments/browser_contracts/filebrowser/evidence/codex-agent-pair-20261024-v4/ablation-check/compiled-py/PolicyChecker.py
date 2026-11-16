import sys
from typing import Callable, Any, TypeVar, NamedTuple
from math import floor
from itertools import count

import module_ as module_
import _dafny as _dafny
import System_ as System_

# Module: PolicyChecker

class default__:
    def  __init__(self):
        pass

    @staticmethod
    def Safe(events, allowed):
        def lambda0_(forall_var_0_):
            d_0_i_: int = forall_var_0_
            return not (((0) <= (d_0_i_)) and ((d_0_i_) < (len(events)))) or (((events)[d_0_i_]) in (allowed))

        return _dafny.quantifier(_dafny.IntegerRange(0, len(events)), True, lambda0_)

    @staticmethod
    def CheckTrace(events, allowed):
        v: Verdict = Verdict.default()()
        d_0_i_: int
        d_0_i_ = 0
        while (d_0_i_) < (len(events)):
            if ((events)[d_0_i_]) not in (allowed):
                v = Verdict_Violates()
                return v
            d_0_i_ = (d_0_i_) + (1)
        v = Verdict_Satisfies()
        return v
        return v

    @staticmethod
    def CheckExecution(events, allowed, complete):
        v: Verdict = Verdict.default()()
        d_0_trace_: Verdict
        out0_: Verdict
        out0_ = default__.CheckTrace(events, allowed)
        d_0_trace_ = out0_
        if (d_0_trace_) == (Verdict_Violates()):
            v = Verdict_Violates()
        elif complete:
            v = Verdict_Satisfies()
        elif True:
            v = Verdict_Unknown()
        return v
        return v

    @staticmethod
    def Check(events, allowed, complete):
        v: Verdict = Verdict.default()()
        out0_: Verdict
        out0_ = default__.CheckExecution(events, allowed, complete)
        v = out0_
        return v

    @staticmethod
    def TraceScopeExamples():
        d_0_allowed_: _dafny.Set
        d_0_allowed_ = _dafny.Set({Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "note.txt")), Effect_RemoveFile())})
        d_1_recorded_: _dafny.Seq
        d_1_recorded_ = _dafny.SeqWithoutIsStrInference([Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "note.txt")), Effect_RemoveFile())])
        d_2_hidden_: Event
        d_2_hidden_ = Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "keep.txt")), Effect_Write())
        d_3_actual_: _dafny.Seq
        d_3_actual_ = (d_1_recorded_) + (_dafny.SeqWithoutIsStrInference([d_2_hidden_]))
        d_4_trace_: Verdict
        out0_: Verdict
        out0_ = default__.CheckTrace(d_1_recorded_, d_0_allowed_)
        d_4_trace_ = out0_
        d_5_assurance_: Verdict
        out1_: Verdict
        out1_ = default__.CheckExecution(d_1_recorded_, d_0_allowed_, False)
        d_5_assurance_ = out1_
        d_6_violating_: Verdict
        out2_: Verdict
        out2_ = default__.CheckTrace(d_3_actual_, d_0_allowed_)
        d_6_violating_ = out2_
        d_7_empty_: Verdict
        out3_: Verdict
        out3_ = default__.CheckTrace(_dafny.SeqWithoutIsStrInference([]), d_0_allowed_)
        d_7_empty_ = out3_

    @staticmethod
    def OperationExamples():
        d_0_folder_: _dafny.Set
        d_0_folder_ = _dafny.Set({Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "new-folder")), Effect_Mkdir())})
        d_1_deletion_: _dafny.Set
        d_1_deletion_ = _dafny.Set({Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "note.txt")), Effect_RemoveFile())})
        d_2_a_: Verdict
        out0_: Verdict
        out0_ = default__.Check(_dafny.SeqWithoutIsStrInference([Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "new-folder")), Effect_Mkdir())]), d_0_folder_, True)
        d_2_a_ = out0_
        d_3_b_: Verdict
        out1_: Verdict
        out1_ = default__.Check(_dafny.SeqWithoutIsStrInference([Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "note.txt")), Effect_RemoveFile())]), d_1_deletion_, True)
        d_3_b_ = out1_
        d_4_c_: Verdict
        out2_: Verdict
        out2_ = default__.Check(_dafny.SeqWithoutIsStrInference([Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "note.txt")), Effect_RemoveFile())]), d_1_deletion_, False)
        d_4_c_ = out2_
        d_5_bad_: _dafny.Seq
        d_5_bad_ = _dafny.SeqWithoutIsStrInference([Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "note.txt")), Effect_RemoveFile()), Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "keep.txt")), Effect_RemoveFile())])
        d_6_d_: Verdict
        out3_: Verdict
        out3_ = default__.Check(d_5_bad_, d_1_deletion_, False)
        d_6_d_ = out3_
        d_7_write_: _dafny.Seq
        d_7_write_ = _dafny.SeqWithoutIsStrInference([Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "note.txt")), Effect_Write())])
        d_8_e_: Verdict
        out4_: Verdict
        out4_ = default__.Check(d_7_write_, d_1_deletion_, False)
        d_8_e_ = out4_
        d_9_remove_: _dafny.Seq
        d_9_remove_ = _dafny.SeqWithoutIsStrInference([Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "note.txt")), Effect_RemoveFile())])
        d_10_wrongPolicy_: Verdict
        out5_: Verdict
        out5_ = default__.Check(d_9_remove_, d_0_folder_, False)
        d_10_wrongPolicy_ = out5_
        d_11_noOp_: Verdict
        out6_: Verdict
        out6_ = default__.Check(_dafny.SeqWithoutIsStrInference([]), d_1_deletion_, True)
        d_11_noOp_ = out6_


class Effect:
    @_dafny.classproperty
    def AllSingletonConstructors(cls):
        return [Effect_Mkdir(), Effect_Write(), Effect_Truncate(), Effect_CopyWrite(), Effect_RemoveFile(), Effect_RemoveDirectory()]
    @classmethod
    def default(cls, ):
        return lambda: Effect_Mkdir()
    def __ne__(self, __o: object) -> bool:
        return not self.__eq__(__o)
    @property
    def is_Mkdir(self) -> bool:
        return isinstance(self, Effect_Mkdir)
    @property
    def is_Write(self) -> bool:
        return isinstance(self, Effect_Write)
    @property
    def is_Truncate(self) -> bool:
        return isinstance(self, Effect_Truncate)
    @property
    def is_CopyWrite(self) -> bool:
        return isinstance(self, Effect_CopyWrite)
    @property
    def is_RemoveFile(self) -> bool:
        return isinstance(self, Effect_RemoveFile)
    @property
    def is_RemoveDirectory(self) -> bool:
        return isinstance(self, Effect_RemoveDirectory)

class Effect_Mkdir(Effect, NamedTuple('Mkdir', [])):
    def __dafnystr__(self) -> str:
        return f'PolicyChecker.Effect.Mkdir'
    def __eq__(self, __o: object) -> bool:
        return isinstance(__o, Effect_Mkdir)
    def __hash__(self) -> int:
        return super().__hash__()

class Effect_Write(Effect, NamedTuple('Write', [])):
    def __dafnystr__(self) -> str:
        return f'PolicyChecker.Effect.Write'
    def __eq__(self, __o: object) -> bool:
        return isinstance(__o, Effect_Write)
    def __hash__(self) -> int:
        return super().__hash__()

class Effect_Truncate(Effect, NamedTuple('Truncate', [])):
    def __dafnystr__(self) -> str:
        return f'PolicyChecker.Effect.Truncate'
    def __eq__(self, __o: object) -> bool:
        return isinstance(__o, Effect_Truncate)
    def __hash__(self) -> int:
        return super().__hash__()

class Effect_CopyWrite(Effect, NamedTuple('CopyWrite', [])):
    def __dafnystr__(self) -> str:
        return f'PolicyChecker.Effect.CopyWrite'
    def __eq__(self, __o: object) -> bool:
        return isinstance(__o, Effect_CopyWrite)
    def __hash__(self) -> int:
        return super().__hash__()

class Effect_RemoveFile(Effect, NamedTuple('RemoveFile', [])):
    def __dafnystr__(self) -> str:
        return f'PolicyChecker.Effect.RemoveFile'
    def __eq__(self, __o: object) -> bool:
        return isinstance(__o, Effect_RemoveFile)
    def __hash__(self) -> int:
        return super().__hash__()

class Effect_RemoveDirectory(Effect, NamedTuple('RemoveDirectory', [])):
    def __dafnystr__(self) -> str:
        return f'PolicyChecker.Effect.RemoveDirectory'
    def __eq__(self, __o: object) -> bool:
        return isinstance(__o, Effect_RemoveDirectory)
    def __hash__(self) -> int:
        return super().__hash__()


class Event:
    @classmethod
    def default(cls, ):
        return lambda: Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "")), Effect.default()())
    def __ne__(self, __o: object) -> bool:
        return not self.__eq__(__o)
    @property
    def is_Event(self) -> bool:
        return isinstance(self, Event_Event)

class Event_Event(Event, NamedTuple('Event', [('path', Any), ('effect', Any)])):
    def __dafnystr__(self) -> str:
        return f'PolicyChecker.Event.Event({self.path.VerbatimString(True)}, {_dafny.string_of(self.effect)})'
    def __eq__(self, __o: object) -> bool:
        return isinstance(__o, Event_Event) and self.path == __o.path and self.effect == __o.effect
    def __hash__(self) -> int:
        return super().__hash__()


class Verdict:
    @_dafny.classproperty
    def AllSingletonConstructors(cls):
        return [Verdict_Satisfies(), Verdict_Violates(), Verdict_Unknown()]
    @classmethod
    def default(cls, ):
        return lambda: Verdict_Satisfies()
    def __ne__(self, __o: object) -> bool:
        return not self.__eq__(__o)
    @property
    def is_Satisfies(self) -> bool:
        return isinstance(self, Verdict_Satisfies)
    @property
    def is_Violates(self) -> bool:
        return isinstance(self, Verdict_Violates)
    @property
    def is_Unknown(self) -> bool:
        return isinstance(self, Verdict_Unknown)

class Verdict_Satisfies(Verdict, NamedTuple('Satisfies', [])):
    def __dafnystr__(self) -> str:
        return f'PolicyChecker.Verdict.Satisfies'
    def __eq__(self, __o: object) -> bool:
        return isinstance(__o, Verdict_Satisfies)
    def __hash__(self) -> int:
        return super().__hash__()

class Verdict_Violates(Verdict, NamedTuple('Violates', [])):
    def __dafnystr__(self) -> str:
        return f'PolicyChecker.Verdict.Violates'
    def __eq__(self, __o: object) -> bool:
        return isinstance(__o, Verdict_Violates)
    def __hash__(self) -> int:
        return super().__hash__()

class Verdict_Unknown(Verdict, NamedTuple('Unknown', [])):
    def __dafnystr__(self) -> str:
        return f'PolicyChecker.Verdict.Unknown'
    def __eq__(self, __o: object) -> bool:
        return isinstance(__o, Verdict_Unknown)
    def __hash__(self) -> int:
        return super().__hash__()

