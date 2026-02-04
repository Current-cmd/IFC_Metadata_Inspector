#!/usr/bin/env python3
"""
Extract Room-to-Elements mapping from IFC file.
Uses IfcRelContainedInSpatialStructure to find which elements belong to which rooms.
"""

import ifcopenshell
import json
import sys

def extract_room_elements(ifc_path):
    print(f"Loading IFC file: {ifc_path}")
    model = ifcopenshell.open(ifc_path)
    
    # Get all spaces
    spaces = model.by_type("IfcSpace")
    print(f"Found {len(spaces)} IfcSpace entities")
    
    # Build room mapping
    room_map = {}
    
    for space in spaces:
        room_data = {
            "globalId": space.GlobalId,
            "name": space.Name or "",
            "longName": space.LongName or "",
            "elements": []
        }
        room_map[space.Name or space.GlobalId] = room_data
    
    # Find containment relationships (IfcRelContainedInSpatialStructure)
    # This tells us which elements are "contained in" which spatial structure (room/storey)
    containment_rels = model.by_type("IfcRelContainedInSpatialStructure")
    print(f"Found {len(containment_rels)} IfcRelContainedInSpatialStructure relationships")
    
    for rel in containment_rels:
        relating_structure = rel.RelatingStructure
        
        # Check if the relating structure is a space (room)
        if relating_structure.is_a("IfcSpace"):
            room_name = relating_structure.Name or relating_structure.GlobalId
            
            if room_name in room_map:
                for element in rel.RelatedElements:
                    room_map[room_name]["elements"].append({
                        "globalId": element.GlobalId,
                        "type": element.is_a(),
                        "name": getattr(element, 'Name', None) or ""
                    })
    
    # Find space boundary relationships (IfcRelSpaceBoundary)
    # This tells us which elements BOUND a space (walls, floors, ceilings)
    boundary_rels = model.by_type("IfcRelSpaceBoundary")
    print(f"Found {len(boundary_rels)} IfcRelSpaceBoundary relationships")
    
    for rel in boundary_rels:
        space = rel.RelatingSpace
        element = rel.RelatedBuildingElement
        
        if space and element:
            room_name = space.Name or space.GlobalId
            
            if room_name in room_map:
                # Check if element not already added
                existing_ids = [e["globalId"] for e in room_map[room_name]["elements"]]
                if element.GlobalId not in existing_ids:
                    room_map[room_name]["elements"].append({
                        "globalId": element.GlobalId,
                        "type": element.is_a(),
                        "name": getattr(element, 'Name', None) or "",
                        "boundary": True  # Mark as boundary element
                    })
    
    # Print summary
    print("\n=== ROOM SUMMARY ===")
    total_elements = 0
    for room_name, data in room_map.items():
        elem_count = len(data["elements"])
        total_elements += elem_count
        if elem_count > 0:
            print(f"{room_name}: {elem_count} elements")
    
    print(f"\nTotal rooms: {len(room_map)}")
    print(f"Total element mappings: {total_elements}")
    
    return room_map

if __name__ == "__main__":
    ifc_path = "Renovation_corrected.ifc"
    if len(sys.argv) > 1:
        ifc_path = sys.argv[1]
    
    room_map = extract_room_elements(ifc_path)
    
    # Save to JSON
    output_path = "room_elements_map.json"
    with open(output_path, 'w') as f:
        json.dump(room_map, f, indent=2)
    
    print(f"\n✅ Saved to {output_path}")
