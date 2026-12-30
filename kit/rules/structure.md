# Structure: encapsulation, decoupling, SOLID, patterns, small units

- **A part keeps its state private** and is given what it needs from outside: its dependencies come from the place where the program is put together, never made inside a feature.
- **No part knows another part's details.** Shared values travel through a declared channel; two parts that need the same thing find it below them both.
- **A feature never names its provider.** It asks for a kind of data and gets one shape. What a provider lacks is a fact carried with the data; its own rules live in one adapter. A new provider edits no feature. A test sends the same data
  through each provider, and through a made-up new one.
- **Functions stay small.** A long function is split by what its parts do; many parameters become one named value.
- **"Nothing happened" and "it failed" are different answers,** and neither is a magic number or an empty text.
- **Old code moves to the new way when it is changed,** not before. A count of what is still old may only fall: freeze today's number in a test and refuse a higher one.
- **A refactor changes no behaviour.** A test pins the old behaviour before the code moves.

## SOLID

Meant for whatever the language offers: a class, a module, a trait, a function that is given another.

| Principle | What it asks | The sign that it is broken |
|---|---|---|
| Single responsibility | a part has one reason to change | its description needs an "and"; two unrelated requests edit the same file (a registry, or the place where the program is put together, is no such sign) |
| Open/closed | a new variant is a new entry beside the others; what works is not opened for it | another branch on a kind, in one more place |
| Liskov substitution | whatever stands in for a part keeps all its promises: it takes at least the same inputs, its answer means the same, and it fails in no new way | the caller asks which one it got; a method that only says "not supported" |
| Interface segregation | a part is given only what it uses | a test has to fake things the part never calls |
| Dependency inversion | the rules of the program state what they need; files, networks, clocks and providers fulfil it from outside | the core imports a database, a web client or the system's time |

One test for all implementations of an interface is how substitution is shown, not claimed.

## Design patterns, where they fit

A pattern answers a problem that is there. Name the problem first; without one, plain code is the better design.

| The problem | A pattern that answers it |
|---|---|
| several ways to do one thing, picked while it runs | Strategy |
| a foreign interface that does not match ours | Adapter |
| caching, retries, limits or measuring around something that works | Decorator |
| many parts want to know when something changes | Observer |
| a new kind should need one entry and no edit elsewhere | Registry, or a Factory that reads it |
| actions that are logged, queued or undone | Command |
| a thing that may only move between certain states | State |
| storage that the rules should not know | Repository |
| a complicated part behind a few calls | Facade |

- **The second case brings the pattern,** not the first: an interface with one implementation is there only for a boundary (storage, network, time, a provider) or for a test that needs it.
- **What the language has already is used:** a function passed in is a Strategy, a list of handlers is an Observer.
- **Put parts together before inheriting.** Inherit only where the child can stand in for the parent everywhere.
- **A pattern used is named in the design,** with the problem it solves here. A known one that was looked at and dropped is worth a line too.
