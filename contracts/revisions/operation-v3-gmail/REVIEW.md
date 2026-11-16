# Retained candidate: not selected for shared operation evaluation

The model generation completed and Dafny reported 54 verified, 0 errors. However,
OperationConformance still combined whole-store Frame and exact inserted body
payload equality. Those are unsuitable for the declared operation-authority verdict.

Additionally, the generator envelope at this time converted all predicates to
`ghost`. This was a generator behavior, not necessarily the model's choice. The
source correction and regression test preserve executable declarations now.

This candidate is retained unchanged. The scoped pilot uses the separately
reviewed v4 executable candidate, with stronger promises still identified separately.
