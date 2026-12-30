# A design review before the first line

Act as lead engineer and architect. Before any code for a feature, or a change that adds structure:

1. **Read the rules and the contract** the work is built on, in full, not from memory.
2. **Ask where it belongs** and what already does this. What would a second copy, a special case, or one part knowing another's details cost later?
3. **Measure before designing when numbers change.** A new default, threshold or formula is tried on recorded data first, in every place that uses it; the design holds the figures before and after.
4. **If the structure carries it,** say so in one line and build. **If it does not,** put the improvement to the user first, with its cost; extend the structure, never work around it.
5. **Ask what else:** where else is the same true or wrong, and what does this work leave out? What is left out is said to the user before building.

The design is a document with a section `## Design review`, a table of ten rows:

| Question | The answer says |
|---|---|
| Framework | the contract it is built on and the rules read for it; if none fits, what the user agreed to |
| Data source | which kinds of data it asks for, and where a provider is named (only in an adapter) |
| Encapsulation | what it keeps to itself |
| Decoupling | what it is given, and which other part's details it knows (none) |
| One home per fact | what exists already and is used, not copied |
| The next one | what is edited when the next variant comes |
| SOLID and patterns | which of the five principles this change touches and how it keeps them; the pattern it uses and the problem that calls for it, or why plain code is enough ([structure.md](structure.md)) |
| Cleanest way | whether this is it; if not, that the user was asked and what they answered |
| What else | where else it applies, what is left out and why, and that the user was told |
| Checked by | who other than its writer read the design, when, and what they found |

- "It rewrites more" is no reason to pass over the cleanest way in silence. It goes to the user with its cost.
- Green checks are no design review. Say what the checks do not cover.
- A design that failed its check twice is not written a third time: ask the user whether it is worth doing.
- A small fix, or a pure speed-up without new structure, needs the rules read and nothing else.
