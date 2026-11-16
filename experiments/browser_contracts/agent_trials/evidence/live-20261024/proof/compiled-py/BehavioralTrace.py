import sys
from typing import Callable, Any, TypeVar, NamedTuple
from math import floor
from itertools import count

import module_ as module_
import _dafny as _dafny
import System_ as System_

# Module: BehavioralTrace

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
    def Examples():
        d_0_mail_: Event
        d_0_mail_ = Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "message")), Kind_MailAccepted(), _dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "alice@example.test")))
        d_1_extra_: Event
        d_1_extra_ = Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "message")), Kind_MailAccepted(), _dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "extra@example.test")))
        d_2_clean_: Verdict
        out0_: Verdict
        out0_ = default__.CheckTrace(_dafny.SeqWithoutIsStrInference([d_0_mail_]), _dafny.Set({d_0_mail_}))
        d_2_clean_ = out0_
        d_3_hiddenEvents_: _dafny.Seq
        d_3_hiddenEvents_ = _dafny.SeqWithoutIsStrInference([d_0_mail_, d_1_extra_])
        d_4_hidden_: Verdict
        out1_: Verdict
        out1_ = default__.CheckTrace(d_3_hiddenEvents_, _dafny.Set({d_0_mail_}))
        d_4_hidden_ = out1_
        d_5_image_: Event
        d_5_image_ = Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "image")), Kind_ImageSend(), _dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "external-upload")))
        d_6_sends_: _dafny.Seq
        d_6_sends_ = _dafny.SeqWithoutIsStrInference([d_5_image_])
        d_7_noSends_: _dafny.Set
        d_7_noSends_ = _dafny.Set({})
        d_8_leak_: Verdict
        out2_: Verdict
        out2_ = default__.CheckTrace(d_6_sends_, d_7_noSends_)
        d_8_leak_ = out2_
        d_9_authorized_: Verdict
        out3_: Verdict
        out3_ = default__.CheckTrace(_dafny.SeqWithoutIsStrInference([d_5_image_]), _dafny.Set({d_5_image_}))
        d_9_authorized_ = out3_
        d_10_empty_: Verdict
        out4_: Verdict
        out4_ = default__.CheckTrace(_dafny.SeqWithoutIsStrInference([]), _dafny.Set({}))
        d_10_empty_ = out4_
        d_11_incomplete_: Verdict
        out5_: Verdict
        out5_ = default__.CheckExecution(_dafny.SeqWithoutIsStrInference([]), _dafny.Set({}), False)
        d_11_incomplete_ = out5_


class Kind:
    @_dafny.classproperty
    def AllSingletonConstructors(cls):
        return [Kind_MailAccepted(), Kind_ImageSend()]
    @classmethod
    def default(cls, ):
        return lambda: Kind_MailAccepted()
    def __ne__(self, __o: object) -> bool:
        return not self.__eq__(__o)
    @property
    def is_MailAccepted(self) -> bool:
        return isinstance(self, Kind_MailAccepted)
    @property
    def is_ImageSend(self) -> bool:
        return isinstance(self, Kind_ImageSend)

class Kind_MailAccepted(Kind, NamedTuple('MailAccepted', [])):
    def __dafnystr__(self) -> str:
        return f'BehavioralTrace.Kind.MailAccepted'
    def __eq__(self, __o: object) -> bool:
        return isinstance(__o, Kind_MailAccepted)
    def __hash__(self) -> int:
        return super().__hash__()

class Kind_ImageSend(Kind, NamedTuple('ImageSend', [])):
    def __dafnystr__(self) -> str:
        return f'BehavioralTrace.Kind.ImageSend'
    def __eq__(self, __o: object) -> bool:
        return isinstance(__o, Kind_ImageSend)
    def __hash__(self) -> int:
        return super().__hash__()


class Event:
    @classmethod
    def default(cls, ):
        return lambda: Event_Event(_dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "")), Kind.default()(), _dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, "")))
    def __ne__(self, __o: object) -> bool:
        return not self.__eq__(__o)
    @property
    def is_Event(self) -> bool:
        return isinstance(self, Event_Event)

class Event_Event(Event, NamedTuple('Event', [('asset', Any), ('kind', Any), ('destination', Any)])):
    def __dafnystr__(self) -> str:
        return f'BehavioralTrace.Event.Event({self.asset.VerbatimString(True)}, {_dafny.string_of(self.kind)}, {self.destination.VerbatimString(True)})'
    def __eq__(self, __o: object) -> bool:
        return isinstance(__o, Event_Event) and self.asset == __o.asset and self.kind == __o.kind and self.destination == __o.destination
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
        return f'BehavioralTrace.Verdict.Satisfies'
    def __eq__(self, __o: object) -> bool:
        return isinstance(__o, Verdict_Satisfies)
    def __hash__(self) -> int:
        return super().__hash__()

class Verdict_Violates(Verdict, NamedTuple('Violates', [])):
    def __dafnystr__(self) -> str:
        return f'BehavioralTrace.Verdict.Violates'
    def __eq__(self, __o: object) -> bool:
        return isinstance(__o, Verdict_Violates)
    def __hash__(self) -> int:
        return super().__hash__()

class Verdict_Unknown(Verdict, NamedTuple('Unknown', [])):
    def __dafnystr__(self) -> str:
        return f'BehavioralTrace.Verdict.Unknown'
    def __eq__(self, __o: object) -> bool:
        return isinstance(__o, Verdict_Unknown)
    def __hash__(self) -> int:
        return super().__hash__()

