# Explaining in English — wording rules

Read this when the explanation is written in English. These rules are
paraphrased from ASD-STE100 (Simplified Technical English, Issue 9), with
the rule number after each one. STE was written because readers of
technical documentation often have limited English, and a word with many
meanings or a long sentence stops them.

Use the rules as defaults for explanatory prose, not as a compliance
target. STE is a specification for aerospace maintenance text and rests
on a controlled dictionary that is not reproduced here; get the
specification itself from ASD (asd-ste100.org). When a rule makes a
sentence harder to read, the reader wins.

## Words

- One technical name per thing; never a synonym for variety (1.11).
- Choose the short, common name when you must name something (1.9). No
  slang or regional words as names (1.10).
- A noun cluster has at most three words. A longer name is written out in
  full once; after that, use a short form or hyphens to show which words
  belong together (2.1, 2.2).
- Use a verb for an action, not a noun built from it: "inspect the log",
  not "do an inspection of the log" (3.7).
- Prefer the one-word verb to a phrasal verb when both exist: "remove",
  not "take out" (9.3). Established technical terms ("roll back", "set
  up") stay.
- One spelling variety through the text; American unless the project sets
  another (1.14).

## Verbs

- Simple tenses: present, past, future, the command form, the infinitive
  (3.2). No stacked auxiliaries such as "would have been being" (3.4).
- Active voice. In a description, passive is acceptable only when the
  doer is unknown (3.6).

## Sentences

- A sentence in a procedure has at most 20 words (5.1); a sentence in a
  description has at most 25 (6.3).
- Do not shorten a sentence by dropping words: keep articles and
  demonstratives before nouns (4.2, 4.5). No telegraphic style.
- In procedures and reference prose, write contractions out (4.2). In a
  chat reply they are fine.
- Break complex content into a vertical list (4.3).
- Join related sentences with connecting words: "then", "but",
  "because", "as a result" (4.4, 6.2).
- No semicolons; write two sentences (8.1).

## Procedures

- Command form, one instruction per sentence unless the actions happen
  at the same time (5.2, 5.3): "Stop the service. Then delete the lock
  file."
- A condition comes first and a comma divides it from the command (5.4):
  "If the build fails, run the tests again."
- A note gives information, never an instruction (5.5).

## Safety wording

- Level words: **Warning** for a risk of loss that cannot be repaired;
  **Caution** for damage that can be repaired; **Note** for information
  (7.1; STE defines the two risk levels as injury or death versus damage
  to objects — the mapping to software is this skill's).
- Start with the command or the condition, then give the risk or the
  possible result (7.2, 7.3): "Warning: make a backup before you run this
  command. The command deletes the table and the data cannot be
  recovered."
- Say "can", not "may" or "could", for a real risk. (This one is from the
  IMO Standard Marine Communication Phrases, not STE.)

## Paragraphs

- One topic per paragraph; at most six sentences (6.5, 6.6).
- Give information gradually: one new thing per sentence, in the order
  the reader needs it (6.1).
