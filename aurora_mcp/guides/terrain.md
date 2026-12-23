# Terrain and buildings
An area is a grid of 10 m tiles. (0, 0) is the southwest corner. Each tile has a terrain type at each of its four
corners, and the toolset picks tiles whose corners fit. So plan by CORNER, not by tile.

1. New area: use the toolset's area wizard. Choose the tileset and size, then save the module.
2. `describe_tileset`: its terrain, crosser (roads, walls, streams) and group (building) names.
3. Plan the whole layout as a small text map and show it to the user before a large job.
4. Open the area. Press num5: the camera looks straight down. Zoom until the WHOLE grid is visible.
5. `look` with a region to find the four grid corners exactly, then `calibrate_view`. Do this again after moving the
   camera, resizing the window or opening another area. A swapped north and south is easy to miss, so paint one
   off-center spot, save, and check it with `area_map` before painting the rest.
6. Choose the terrain in the right-hand palette, then `click_world`:
   - base terrain: mode "corner". One click sets the four tiles meeting at that corner.
   - features and groups (buildings, bridges): mode "tile". They sit on tiles. Test how one lands relative to the
     cursor before placing several, and leave room for its rows and columns.
   - roads, walls, streams: paint in order along the path.
7. Look after each batch. Save, then `area_map` or `verify_terrain`.

Order: ground, height, water, roads and walls, buildings, then single features. Large base changes later can wipe features.
Shift+right-click a base tile cycles its look. Select a tile and press Delete to remove a feature; connected pieces can
go too. The toolset refuses combinations that the tileset has no tile for: leave a gap or use an in-between terrain.
Good areas have an entrance, a focal point, a reason for each building, uneven edges, and clear walking routes.
