# R8 Hair

Date: 2026-12-30. Order of the owner: "Make me more good-looking hairstyles."

![All styles](../review/sheets/R8_1_Hairstyles.jpg)

## State
| Part | State |
|---|---|
| Thirteen hairstyles out of single strands, own designs | Passed the engineering checks. **Waiting for the owner's art review** |
| They follow every face, head size, figure, pose and movement, lie on shoulders and clothes | Passed the engineering checks. **Waiting for the owner's art review** |
| Hair swings in walk, run, jump and turn, in a breeze, and live while she is posed by hand | Passed the engineering checks. **Waiting for the owner's art review** |
| Colours, cut, volume, extra curls, tab Hair | Passed the engineering checks. **Waiting for the owner's art review** |
| Light version for games: strips with one texture, three levels, export | Engineering checks passed for what is there. Partly completed: hair physics in the engine is prepared, not built |
| Lashes and brows out of single hairs, fuzz, body hair | Not started, next step of the realistic face |
| Combing by hand | Not started |

## The styles
| Style | Name in the files |
|---|---|
| Long soft waves | `waves` |
| Half up, soft waves | `half` |
| Sleek and straight | `sleek` |
| Layers with curtain fringe | `layers` |
| Full fringe with side locks | `fringe` |
| Shoulder length, tousled | `beach` |
| Bob | `bob` |
| Full curls | `curls` |
| Short crop | `pixie` |
| High ponytail | `ponytail` |
| Twin tails | `twins` |
| Low bun | `bun` |
| Side braid | `braid` |

Sixteen ready colours, and free colours for roots, tips, lighter locks and hair band. Every slider works on every style: length 30 to 130 percent, volume, extra curls and their size, thickness and number of strands.

## How it is made
**The style.** A generator lays about 4,000 leading strands on the head, one short step after the other, like a comb: parting, direction, volume above the skin, weight. Then locks are gathered, waved, cut and turned at the ends. Tied styles are combed to a band, the tail, bun or braid starts there. The hairline is an own line with soft, thin hair at the edge. `hair/styles.py` holds every design in a few lines.

**The full head.** Inside Blender 75,000 strands are filled in between the leading strands in about a second, each with a little way of its own. The window shows the same style as about 13,000 fine ribbons (fewer and finer ones for wavy styles), so it stays quick.

**It follows.** Every strand knows its place on the skin of the head and goes along with every face, head size and expression at once, without any script.

**It moves.** 260 guide strands with 16 points each are worked out like chains that keep their length. Near the scalp the style holds, further down the hair hangs, swings and comes to rest on neck, shoulders, back and whatever she wears. The result is stored in the file like the movement of the clothes: a pose at rest, or one shape for every picture of a movement. The solver is own work after published methods.

![Close](../review/sheets/R8_4_Close.jpg)

**Below the hair** the skin takes a soft shade of the hair colour. The first portrait hair, whose colours came out of reference pictures without cleared rights, is no longer in the character file.

![In movement and with clothes](../review/sheets/R8_2_In_movement.jpg)

## For games
| Level | Triangles, high ponytail |
|---|---|
| 0, near | 18,082 |
| 1, middle | 8,146 |
| 2, far | 2,346 |

One texture of 1,024 points (colour with cut-out, relief, roughness), painted by the project itself in the chosen colours. The file hangs on the head bone of the character skeleton. Movement is in the shapes `hair_00` and so on, so it plays without physics. For live hair in the engine, `*.hair.json` holds 14 chains of five points for spring bones, and the second UV set says how freely every point moves.

![Light version](../review/sheets/R8_3_For_games.jpg)

## Checks
| Check | Result |
|---|---|
| Tests in Blender 4.3, all styles, five figures, four movements, all outfits | 49 of 49 |
| Tests in Blender 5.2, short | 23 of 23 |
| Real window of Blender, all buttons | 17 of 17 |
| Standing, all styles: strand points inside body or head | At most 0.09 percent |
| Roots of the strands against the skin | At most 1.28 mm |
| In the middle of walk, run, jump, turn: points inside the body | At most 0.28 percent |
| With outfits: points inside the cloth | 0.22 to 9.19 percent, worst: pilot |
| Working out a pose, a movement | About 3 seconds, 3.3 to 5.6 seconds (two slow processor cores) |
| One update of the hair in the window | 39 ms (same machine) |
| Exported waves on the exported character in Godot 4.4.1 | Load, sit on the head, move with the walk |
| Older parts with the new file: skin, skeleton, clothes (coat and hooded rogue), tab Clothes in a real window | 17 of 17, 25 of 25, 8 of 8, 29 of 29 |

## Known limits
- With the pilot armour and the trench coat some hair goes behind the edge of the chest plate or below the collar.
- In the jump the long front hair can fly across the face for a moment. That happens to real hair too. **Looseness** makes it calmer.
- The bun and the braid move as a whole near the head. The single plaits do not shift against each other.
- The light version of the braid is coarser than the strands, and the far level is only for a distance.
- Hands do not hold or push the hair apart. It lies on arms like on the rest of the body.
- For a picture with all strands Blender needs 3 to 4 GB of memory, and more time than without hair.
- Brows are still the painted ones. They take the hair colour when **Brows to match** is on.
