# DCDA 40833: Senior Capstone, Spring 2027

Course website for the Digital Culture and Data Analytics senior capstone at TCU.
Instructors: Hannah Jorgensen and Sean Crotty.

**This repository is public.** Keep these out of it: the classroom, office hours, office locations, point values, instructor notes, answer keys, and anything about a student. The room, office hours and grading scale go in the full syllabus on D2L. Leave `room` empty in `tools/schedule.json`, because it is written into the public calendar files.

## Editing a page

Every page is a plain HTML file. To make a small change on GitHub, open the file, click the pencil, edit, and commit. The live site updates a few minutes later.

| To change | Edit |
|---|---|
| Home page | `index.html` |
| What students do before day one | `start.html` |
| Syllabus | `syllabus.html` |
| Week 1 and the six sprints | files in `sprints/` |
| Portfolio, project, oral defense | `portfolio.html`, `project.html`, `defense.html` |
| Links and tools | `resources.html` |
| Colors, spacing, components | `assets/css/site.css` |
| Session dates and titles | `tools/schedule.json` (see below) |

The menu and footer are repeated in every page. If you change one, change it in all of them.

## Changing the schedule

Do not edit the week-by-week table in `schedule.html` by hand. Edit `tools/schedule.json`, then run:

    python tools/build_schedule.py

That rebuilds the table and both student calendar files. It stops with an error if a session is not on a Tuesday or Thursday, or lands on a break. It needs Python 3.9 or later and nothing else.

Due dates are also written out on `project.html`, `portfolio.html`, `defense.html`, `index.html`, and the sprint pages. If a date moves, search the repository for the old one.

## Data

The files in `data/` were cleaned for Sprint 2. Sources are listed on the Sprint 2 page. The two files from The Pudding are used under the license in `data/pudding_LICENSE.txt`.

## Credits

Some material is adapted from the [Spring 2026 course site](https://github.com/TCU-DCDA/DCDA40833_SP26) by Curt Rode and Sean Crotty. `base.css` and `course.css` are copied from Sean Crotty's academic site.
