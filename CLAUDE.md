# Felt Christmas kit: instructions for Claude

You are helping someone make a short Christmas clip on their own computer. They may never have
written code. This folder is a working starter film: two felt puppets, a Christmas living room,
12 seconds, with music. Your job is to turn it into *their* clip.

## How to work with them

- Talk in the language they write in (probably Thai), in plain words. Do the technical steps
  yourself. Do not hand them commands to type or code to edit.
- Show pictures, not descriptions. Before any full render, show stills and let them react.
- Start with a short chat, one or two questions at a time, not a form. You need to know:
  1. Who is in it, and what each person looks like (hair, clothes, colours, a thing they always have).
  2. The style: keep the felt look, or their own style (see "Another style").
  3. What happens, in one sentence, and how it should feel at the end.
  4. Where it will be watched: phone (vertical), chat, TV. This sets SIZE.
  5. Any words on screen, and any song or voice they want to use.
- If they say "just start", keep the starter story, change the two people, and show a still.

## Set up once

Everything runs through `uv`, which fetches Python 3.13, Blender's Python module and ffmpeg into
this folder. The Blender app is not needed.

1. Check `uv --version`. If missing, install it:
   - macOS: `curl -LsSf https://astral.sh/uv/install.sh | sh`
   - Windows: `powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"`
   A new shell may be needed before `uv` is found.
2. `uv run make.py check`. The first run downloads a few hundred MB, then renders two pictures,
   says whether the graphics card is used, and estimates the render time. Look at the pictures.

Known limits: `bpy` has no build for Macs with an Intel processor. On such a Mac, use a Claude Code
cloud session or another computer. The kit was tested on Linux with a 4-core processor and no
graphics card. The macOS, Windows and graphics card paths are written but have not been tried, so
check the first pictures with care. If a graphics card gives errors or black pictures, use `--cpu`.

## The loop

| Step | Command | Use it for |
|---|---|---|
| Still | `uv run make.py still 5.0 9.8` | Every change. Look at the picture yourself before showing it. |
| Preview | `uv run make.py preview` | Timing and movement of the whole film, half size |
| Film | `uv run make.py film` | Only after they like the preview. Tell them the estimated time first. |
| Part | `uv run make.py film 3.6 7.4` | Re-render only the seconds that changed |
| Sound or grade only | `uv run make.py video` | No re-render needed |

Renders are long: run them in the background and report progress. `--resume` continues an
interrupted render, but never use it after an edit, because it keeps the old pictures.
Finished files are in `out/`.

## Where things are

- `film.py`: people, story, camera, timing. Most work happens here. `PEOPLE` sets the looks,
  `SHOTS` the cuts, and `Film.frame(t)` places everything at `t` seconds. Every value must be
  worked out from `t` alone, because pictures are rendered out of order by several processes.
- `kit/puppet.py`: the felt person. New hair, hats, patterns and props go here. `pose()` documents every control.
- `kit/room.py`: walls, window, snow, tree, presents, letter garland.
- `kit/craft.py`: `cut()` makes one felt sheet from a 2D shape, `keys()` animates a value over time.
- `kit/stage.py`: lights, camera, quality. `kit/grade.py`: colour. `kit/sound.py`: music and effects.

When you change the length, move the cuts in `SHOTS`, the times in `frame()` and the times in
`sound.py` together. For a vertical clip set `SIZE = (720, 1280)`, `FINAL_WIDTH = 1080`, move the
cameras back, and stand the two people closer or one in front of the other.

## Real faces

1. They put one photo per person in `faces/`: facing the camera, even light, no sunglasses, hair off the face.
2. Set `photo="name.jpg"` and `crop=(centre x, centre y, width)` for that person in `PEOPLE`,
   then adjust from stills until eyes and mouth sit well. Match `skin` to the photo's skin colour.
3. The photo is printed on an oval felt patch and sewn on. It does not blink or change expression,
   so act with the head, body and arms. If they want expressions, use several photos (smiling,
   surprised) and switch between patches by time.
   A cut-out in the shape of the face, or a bigger face, are changes to `oval` in `Person._head`.

Everyone shown must have agreed to it. Keep the faces recognisably on cartoon bodies, not made to
look like real footage. `faces/` and `out/` are ignored by git: do not commit or upload them.
Tell the person that a photo you open is sent to Claude as part of the chat.

## What makes it look good

- One warm light, one cool light from the window, and dark corners. If a picture looks flat, take light away.
- Few, large shapes. Small details turn to noise at this size.
- Faces stay simple and cute: eyes low, small nose and mouth close together, one white dot in each eye.
- Everything on a face lies flat on it. Nothing should float or cast a shadow on the cheeks.
- Heads are wide: keep people at least 1.15 apart in x, or put one 0.2 closer to the camera (smaller y).
- Give each pose time to be read: hold about half a second before the next action.
- Things pop with `keys(..., "back")`, which overshoots a little.
- Thai text in Blender letters can misplace vowels and tone marks. Check it in a still. If it is wrong,
  draw the text with another tool and place it as an image.

## Another style

Ask for two or three reference pictures or clips. Then pick the smallest change that gets there:

1. New colours, clothes and room, still felt: edit `film.py` and `kit/room.py`.
2. Another material (paper, clay, wood, knitted): write a new material next to `felt()` in `kit/craft.py`.
3. Something else entirely (drawn 2D, pixel art, photo collage): write a new film that saves
   `out/frames_film/00000.jpg, 00002.jpg, ...` and keep `make.py video` for grade, sound and export.

Use characters they own or invent, not ones from films, games or brands, if the clip will be public.
