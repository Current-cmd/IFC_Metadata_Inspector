# IFC Metadata Inspector

A Cesium-based tool for inspecting and visualizing IFC building data with room isolation and highlighting capabilities.

## Quick Start

```bash
# Navigate to the project directory
cd debug_inspector

# Start a local HTTP server
python3 -m http.server 8080

# Open in browser
http://localhost:8080
```

## Features

- **Room Highlighting** - Select a room from the dropdown to highlight its elements in green
- **Two Display Modes**:
  - **Transparent** - Shows highlighted room with the rest of the building at 15% opacity
  - **Isolated** - Only shows the highlighted room elements
- **Metadata Inspection** - Click any element to view its IFC properties
- **Search Tools** - Find all IfcSpaces or search by GlobalId

## Configuration

Edit `index.html` to change:
- `TOKEN` - Your Cesium Ion access token
- `ASSET_ID` - The Cesium Ion asset ID for your IFC tileset
- Room map JSON file in `loadRoomMap()` function

## Files

| File | Description |
|------|-------------|
| `index.html` | Main application |
| `RoomWallMapping_*.json` | Room-to-element mapping data |
| `analyze_ifc.py` | Script to analyze IFC files |
| `extract_room_map.py` | Script to extract room mappings |
| `spatial_room_map.py` | Script for spatial room analysis |

## Requirements

- Modern web browser with WebGL support
- Python 3.x (for local server)
- Cesium Ion account with uploaded IFC tileset
