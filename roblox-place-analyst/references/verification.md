# Evidence workflows

## Compare games or check claims

Resolve each input separately. Keep the specific place, mode, version, device and date attached to every observation. Compare the first decision, resource constraint, consequence of failure, persistence and next prototype test. Make explicit when a mechanic is only advertised. A visit count, review score or release date cannot establish retention.

For a complex report prepare a temporary JSON file like [the example](../examples/evidence.json) and run `python -B scripts/evidence.py observations.json`. Read the output before writing conclusions. Every source needs a public URL and an origin label assigned after checking it. Reuse an origin for translated pages, mirrors, developer descriptions repeated via API, or articles derived entirely from a press release. A separate byline alone cannot establish independence. Place source IDs in support and against for each narrow claim. The tool counts distinct assigned origins. It does not interpret articles. If evidence conflicts, cite both, check version drift and leave unresolved differences open. A strong primary source may suffice for a published feature. It cannot prove hidden implementation.

## Visual asset matching

Identify a generic object category and a suitable view. Prefer an isolated object in a gameplay frame to a stylized cover image. Select the object's rectangle from a visible image. Avoid sending the user's file or identifying descriptions to remote services. Search only generic terms. Use Pillow from requirements-video.txt.

```sh
python -B scripts/match.py --reference frame.png --roi 20,30,240,160 --models "truss bridge" --free --no-scripts
python -B scripts/match.py --image-id 138238208677416 --roi 0,48,237,157 --models tractor --free --no-scripts
```

The first command analyzes a local file or video frame. The second uses a public Roblox image ID at nominal 384 × 216. Check actual dimensions. Do not use a place ID as an image ID. Model search and thumbnail requests are online. The local image stays on disk. Skip online search for offline-only tasks.

The distance uses foreground RGB histogram (45%), rough luminance layout (30%) and aspect ratio (25%). Smaller means visually closer under this metric. It is not a probability, a classifier or a match to a creator's source files. A busy background, rotation or camera angle can reverse results. Keep unavailable previews unscored.

Inspect several candidate previews. **Reject wrong object categories** even when ranked first. Compare silhouette and functional parts, scale cues, art style and modifications. A billboard depicting cards is unsuitable as a loose card. For a farm tractor verify wheel layout and implement attachment. If thumbnails cannot be reviewed, label results as unreviewed and withhold visual conclusions. Report which candidate you chose over the raw ranking and why. Preserve the asset attribution rules in SKILL.md.

## Route evidence

Record a route per source and mode with points in increasing milliseconds. Use only visible zone labels or reviewer labels clearly described as such. Set continuousFromPrevious to true only after watching an uninterrupted traversal between those two points. Leave it absent for jumps, cuts, teleportation, chapter markers or unreviewed time. Render the returned Mermaid diagram and give a legend. Solid edges are observed traversal. Dotted edges show only chronology. Never infer coordinates, adjacency, distance or return access from editing. Where multiple runs disagree, split routes. Keep proposed layouts separate from the observed map.

## Read-only Studio comparison

Only inspect a user's selected project when the request involves it. With Roblox Studio tools, start with list_roblox_studios and use the exact studio_id throughout. Load applicable Studio skills with list_roblox_skills and get_roblox_skill as available. With multiple plausible targets ask which one to inspect. Never open a public reference as the user's project. If unavailable, use a supplied XML export or screenshot and state the coverage gap.

1. Check get_studio_state. Limit search_game_tree to relevant zones and services. Inspect selected instances via inspect_instance to establish hierarchy, anchors, model references, relevant attributes and visible transforms. Use a Studio screenshot only when useful and permitted.
2. Compare *existing → missing → proposed change → test*. Include exact instance paths and model references for the user's project. Distinguish edit-time layout from runtime generation. Confirm walkability with an actual test only when authorized.
3. No import, execution, save, purchase or publish is part of read-only analysis. Do not upload project contents. Request scope before expanding from structure to unrelated code.
