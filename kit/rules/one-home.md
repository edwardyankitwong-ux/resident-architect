# Every fact has one home (DRY)

A fact is a value, a name, a colour, a rule, a piece of wording or a calculation. It is stated once and read everywhere else.

- **Before writing a helper, search for one.** Two places that do the same work use one function; the change that needs the second moves both onto it.
- **Declare once, derive the rest.** Lists shown in several places are read from the declaration, never typed again.
- **No "keep in step with" comments.** Such a comment says a fact has two homes. Make one read the other.
- **When it cannot be one home yet,** say why at the copy and add a test that fails when the two drift apart.
