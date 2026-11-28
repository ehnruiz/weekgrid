# weekgrid

Plot your commits on a grid of the week, seven days down and twenty-four hours across.

![A grid of the week, seven days by twenty-four hours, shaded by number of commits, with Monday to Friday 8 to 5 outlined](example.svg)

I wrote this for an essay, [The Stream of Consciousness](https://mister99.dev/essay/the-stream-of-consciousness/), about what happened to my working hours once AI agents started committing under my name. The essay ends by asking readers to plot their own week. This is the script that does it.

## Run it

It needs Python 3.8 or later and git. There is nothing to install.

```bash
python3 weekgrid.py ~/projects --since 2026-09-11 --until 2026-11-22
```

It prints five numbers and writes `weekgrid.svg`. These are mine, and the picture above is the grid they come from.

```text
4,943 commits in 73 days (2026-09-11 to 2026-11-22), across 38 repositories
73 of 73 days with at least one
31% landed Monday to Friday between 8 and 5
36% landed on a Saturday or a Sunday
163 of 168 hours of the week hold at least one commit
```

## Options

| Option | What it does | Default |
| --- | --- | --- |
| `paths` | Repositories, or folders that contain them | `.` |
| `--author` | Name or email to match | `git config user.email` |
| `--since`, `--until` | Date range | all history |
| `--depth` | Folder levels to search for repositories | 2 |
| `--out` | Where to write the SVG | `weekgrid.svg` |
| `--title` | Title printed on the picture | `My week in commits` |

## What the picture can and cannot say

- It counts commits on every branch of your local clones, once each, even when the same commit is in several clones.
- Each commit sits at the hour shown on the clock of the machine that made it. A commit made on a server in another time zone lands at that server's hour.
- A commit is a small unit, and agents make smaller ones than people do. Read the grid for when work landed, and leave how much to other measures.
- It cannot say who was at the keyboard. A commit an agent made under your name looks the same as one you typed.

The outlined rectangle is Monday to Friday, 8:00 to 16:59. Then ask which squares had you in them, and which ones should have.

## License

MIT
