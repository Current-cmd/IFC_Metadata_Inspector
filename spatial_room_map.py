#!/usr/bin/env python3
"""
Spatial Room-to-Elements mapping using geometry.
Finds elements by checking if their position falls within room bounding boxes.
"""

import ifcopenshell
import ifcopenshell.geom
import json
import sys
from collections import defaultdict

def get_element_centroid(element, settings):
    """Get the centroid (center point) of an element's geometry."""
    try:
        shape = ifcopenshell.geom.create_shape(settings, element)
        verts = shape.geometry.verts
        
        if len(verts) == 0:
            return None
        
        # Calculate centroid from vertices
        x_coords = verts[0::3]
        y_coords = verts[1::3]
        z_coords = verts[2::3]
        
        centroid = (
            sum(x_coords) / len(x_coords),
            sum(y_coords) / len(y_coords),
            sum(z_coords) / len(z_coords)
        )
        return centroid
    except Exception as e:
        return None

def get_element_bbox(element, settings):
    """Get the bounding box of an element."""
    try:
        shape = ifcopenshell.geom.create_shape(settings, element)
        verts = shape.geometry.verts
        
        if len(verts) == 0:
            return None
        
        x_coords = verts[0::3]
        y_coords = verts[1::3]
        z_coords = verts[2::3]
        
        bbox = {
            'min': (min(x_coords), min(y_coords), min(z_coords)),
            'max': (max(x_coords), max(y_coords), max(z_coords))
        }
        return bbox
    except Exception as e:
        return None

def bbox_contains_point(bbox, point):
    """Check if a bounding box contains a point (with some tolerance)."""
    tolerance = 0.1  # 10cm tolerance
    return (
        bbox['min'][0] - tolerance <= point[0] <= bbox['max'][0] + tolerance and
        bbox['min'][1] - tolerance <= point[1] <= bbox['max'][1] + tolerance and
        bbox['min'][2] - tolerance <= point[2] <= bbox['max'][2] + tolerance
    )

def bbox_intersects(bbox1, bbox2):
    """Check if two bounding boxes intersect."""
    return (
        bbox1['min'][0] <= bbox2['max'][0] and bbox1['max'][0] >= bbox2['min'][0] and
        bbox1['min'][1] <= bbox2['max'][1] and bbox1['max'][1] >= bbox2['min'][1] and
        bbox1['min'][2] <= bbox2['max'][2] and bbox1['max'][2] >= bbox2['min'][2]
    )

def main(ifc_path):
    print(f"Loading IFC file: {ifc_path}")
    model = ifcopenshell.open(ifc_path)
    
    # Geometry settings
    settings = ifcopenshell.geom.settings()
    settings.set(settings.USE_WORLD_COORDS, True)
    
    # Get all spaces
    spaces = model.by_type("IfcSpace")
    print(f"Found {len(spaces)} IfcSpace entities")
    
    # Get bounding boxes for all spaces
    print("\n=== Computing Space Bounding Boxes ===")
    space_bboxes = {}
    for i, space in enumerate(spaces):
        bbox = get_element_bbox(space, settings)
        if bbox:
            space_name = space.Name or space.GlobalId
            space_bboxes[space_name] = {
                'space': space,
                'bbox': bbox,
                'elements': []
            }
            if (i + 1) % 20 == 0:
                print(f"  Processed {i+1}/{len(spaces)} spaces...")
    
    print(f"  Got bounding boxes for {len(space_bboxes)} spaces")
    
    # Get all building elements
    element_types = [
        "IfcWall", "IfcWallStandardCase", "IfcDoor", "IfcWindow",
        "IfcSlab", "IfcColumn", "IfcBeam", "IfcStair", "IfcRailing",
        "IfcFurniture", "IfcFurnishingElement", "IfcBuildingElementProxy",
        "IfcCovering", "IfcCurtainWall", "IfcMember", "IfcPlate"
    ]
    
    all_elements = []
    for etype in element_types:
        elements = model.by_type(etype)
        all_elements.extend(elements)
    
    print(f"\n=== Computing Element Positions ({len(all_elements)} elements) ===")
    
    # For each element, find which space(s) it belongs to
    element_count = 0
    matched_count = 0
    
    for i, element in enumerate(all_elements):
        centroid = get_element_centroid(element, settings)
        
        if centroid:
            element_count += 1
            
            # Check which spaces contain this element
            for space_name, space_data in space_bboxes.items():
                if bbox_contains_point(space_data['bbox'], centroid):
                    space_data['elements'].append({
                        'globalId': element.GlobalId,
                        'type': element.is_a(),
                        'name': getattr(element, 'Name', '') or '',
                        'source': 'spatial'
                    })
                    matched_count += 1
        
        if (i + 1) % 100 == 0:
            print(f"  Processed {i+1}/{len(all_elements)} elements... (matched: {matched_count})")
    
    print(f"\n  Total elements with geometry: {element_count}")
    print(f"  Total spatial matches: {matched_count}")
    
    # Build final room map
    print("\n=== RESULTS ===")
    room_map = {}
    total_elements = 0
    
    for space_name, space_data in space_bboxes.items():
        if len(space_data['elements']) > 0:
            space = space_data['space']
            room_map[space_name] = {
                'globalId': space.GlobalId,
                'name': space.Name or '',
                'longName': space.LongName or '',
                'elements': space_data['elements']
            }
            total_elements += len(space_data['elements'])
            print(f"  {space_name}: {len(space_data['elements'])} elements")
    
    print(f"\nTotal: {len(room_map)} rooms with {total_elements} elements")
    
    # Save
    with open("room_elements_spatial.json", 'w') as f:
        json.dump(room_map, f, indent=2)
    
    print(f"\n✅ Saved to room_elements_spatial.json")
    return room_map

if __name__ == "__main__":
    ifc_path = "Renovation_corrected.ifc"
    if len(sys.argv) > 1:
        ifc_path = sys.argv[1]
    
    main(ifc_path)
