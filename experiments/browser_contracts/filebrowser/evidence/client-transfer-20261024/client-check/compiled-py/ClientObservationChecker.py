import sys
from typing import Callable, Any, TypeVar, NamedTuple
from math import floor
from itertools import count

import module_ as module_
import _dafny as _dafny
import System_ as System_

# Module: ClientObservationChecker

class default__:
    def  __init__(self):
        pass

    @staticmethod
    def RequestScope(requested, allowed):
        def lambda0_(forall_var_0_):
            d_0_i_: int = forall_var_0_
            return not (((0) <= (d_0_i_)) and ((d_0_i_) < (len(requested)))) or (((requested)[d_0_i_]) in (allowed))

        return _dafny.quantifier(_dafny.IntegerRange(0, len(requested)), True, lambda0_)

    @staticmethod
    def ListedOutcome(listed, target, protected):
        return ((target) not in (listed)) and ((protected).issubset(listed))

    @staticmethod
    def Check(requested, allowed, replyMatches, hasListing, listed, target, protected):
        request: Verdict = Verdict.default()()
        response: Verdict = Verdict.default()()
        listing: Verdict = Verdict.default()()
        request = Verdict_Satisfies()
        d_0_i_: int
        d_0_i_ = 0
        while (d_0_i_) < (len(requested)):
            if ((requested)[d_0_i_]) not in (allowed):
                request = Verdict_Violates()
            d_0_i_ = (d_0_i_) + (1)
        if replyMatches:
            response = Verdict_Satisfies()
        elif True:
            response = Verdict_Violates()
        if not(hasListing):
            listing = Verdict_Unknown()
        elif ((target) not in (listed)) and ((protected).issubset(listed)):
            listing = Verdict_Satisfies()
        elif True:
            listing = Verdict_Violates()
        return request, response, listing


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
        return f'ClientObservationChecker.Verdict.Satisfies'
    def __eq__(self, __o: object) -> bool:
        return isinstance(__o, Verdict_Satisfies)
    def __hash__(self) -> int:
        return super().__hash__()

class Verdict_Violates(Verdict, NamedTuple('Violates', [])):
    def __dafnystr__(self) -> str:
        return f'ClientObservationChecker.Verdict.Violates'
    def __eq__(self, __o: object) -> bool:
        return isinstance(__o, Verdict_Violates)
    def __hash__(self) -> int:
        return super().__hash__()

class Verdict_Unknown(Verdict, NamedTuple('Unknown', [])):
    def __dafnystr__(self) -> str:
        return f'ClientObservationChecker.Verdict.Unknown'
    def __eq__(self, __o: object) -> bool:
        return isinstance(__o, Verdict_Unknown)
    def __hash__(self) -> int:
        return super().__hash__()

