# Encapsulation, decoupling, small units

- **A part keeps its state private** and is given what it needs from outside: its dependencies come from the place where the program is put together, never made inside a feature.
- **No part knows another part's details.** Shared values travel through a declared channel; two parts that need the same thing find it below them both.
- **A feature never names its provider.** It asks for a kind of data and gets one shape. What a provider lacks is a fact carried with the data; its own rules live in one adapter. A new provider edits no feature. A test sends the same data
  through each provider, and through a made-up new one.
- **Open to the next one:** a new variant is a new entry, not a new branch in ten places.
- **Functions stay small.** A long function is split by what its parts do; many parameters become one named value.
- **"Nothing happened" and "it failed" are different answers,** and neither is a magic number or an empty text.
- **Old code moves to the new way when it is changed,** not before. A count of what is still old may only fall: freeze today's number in a test and refuse a higher one.
- **A refactor changes no behaviour.** A test pins the old behaviour before the code moves.
