#!/usr/bin/env python3
"""
Enhanced Room-to-Elements mapping extractor.
Explores multiple relationship types in IFC.
"""

import ifcopenshell
import json
import sys

def analyze_ifc_relationships(ifc_path):
    print(f"Loading IFC file: {ifc_path}")
    model = ifcopenshell.open(ifc_path)
    
    # Get all spaces
    spaces = model.by_type("IfcSpace")
    print(f"\n=== SPACES: {len(spaces)} ===")
    
    # Build space lookup by GlobalId
    space_by_id = {s.GlobalId: s for s in spaces}
    space_by_name = {s.Name: s for s in spaces if s.Name}
    
    # Initialize room map
    room_map = {}
    for space in spaces:
        room_map[space.Name or space.GlobalId] = {
            "globalId": space.GlobalId,
            "name": space.Name or "",
            "longName": space.LongName or "",
            "storeyName": "",
            "elements": [],
            "boundingElements": []
        }
    
    # 1. IfcRelContainedInSpatialStructure - direct containment
    print("\n=== IfcRelContainedInSpatialStructure ===")
    containment_rels = model.by_type("IfcRelContainedInSpatialStructure")
    contained_count = 0
    storey_contained = 0
    
    for rel in containment_rels:
        structure = rel.RelatingStructure
        
        if structure.is_a("IfcSpace"):
            room_name = structure.Name or structure.GlobalId
            if room_name in room_map:
                for element in rel.RelatedElements:
                    room_map[room_name]["elements"].append({
                        "globalId": element.GlobalId,
                        "type": element.is_a(),
                        "name": getattr(element, 'Name', "") or "",
                        "source": "contained"
                    })
                    contained_count += 1
        elif structure.is_a("IfcBuildingStorey"):
            storey_contained += len(rel.RelatedElements)
    
    print(f"  Elements in spaces: {contained_count}")
    print(f"  Elements in storeys (not spaces): {storey_contained}")
    
    # 2. IfcRelSpaceBoundary - elements that bound spaces (walls, slabs, etc.)
    print("\n=== IfcRelSpaceBoundary ===")
    boundary_rels = model.by_type("IfcRelSpaceBoundary")
    boundary_count = 0
    
    for rel in boundary_rels:
        space = rel.RelatingSpace
        element = rel.RelatedBuildingElement
        
        if space and element:
            room_name = space.Name or space.GlobalId
            if room_name in room_map:
                # Check if not already added
                existing = [e["globalId"] for e in room_map[room_name]["elements"]]
                if element.GlobalId not in existing:
                    room_map[room_name]["boundingElements"].append({
                        "globalId": element.GlobalId,
                        "type": element.is_a(),
                        "name": getattr(element, 'Name', "") or "",
                        "source": "boundary"
                    })
                    boundary_count += 1
    
    print(f"  Boundary elements: {boundary_count}")
    
    # 3. Check property sets for room references
    print("\n=== Property Set Analysis ===")
    pset_rels = model.by_type("IfcRelDefinesByProperties")
    room_property_count = 0
    
    # Look for properties that might reference rooms
    room_properties = ['Room', 'RoomName', 'RoomNumber', 'Space', 'SpaceName', 'SpaceNumber']
    
    for rel in pset_rels:
        try:
            pset_def = rel.RelatingPropertyDefinition
            if pset_def.is_a("IfcPropertySet"):
                for prop in pset_def.HasProperties:
                    if hasattr(prop, 'Name') and prop.Name in room_properties:
                        if hasattr(prop, 'NominalValue') and prop.NominalValue:
                            value = str(prop.NominalValue.wrappedValue)
                            if value in space_by_name:
                                for obj in rel.RelatedObjects:
                                    if hasattr(obj, 'GlobalId'):
                                        room_name = value
                                        existing = [e["globalId"] for e in room_map[room_name]["elements"]]
                                        if obj.GlobalId not in existing:
                                            room_map[room_name]["elements"].append({
                                                "globalId": obj.GlobalId,
                                                "type": obj.is_a(),
                                                "name": getattr(obj, 'Name', "") or "",
                                                "source": f"pset:{prop.Name}"
                                            })
                                            room_property_count += 1
        except Exception as e:
            pass
    
    print(f"  Elements found via properties: {room_property_count}")
    
    # 4. Try to get storey for each space
    print("\n=== Storey Assignment ===")
    aggregates = model.by_type("IfcRelAggregates")
    for agg in aggregates:
        if agg.RelatingObject.is_a("IfcBuildingStorey"):
            storey_name = agg.RelatingObject.Name
            for part in agg.RelatedObjects:
                if part.is_a("IfcSpace"):
                    room_name = part.Name or part.GlobalId
                    if room_name in room_map:
                        room_map[room_name]["storeyName"] = storey_name
    
    # 5. Summary
    print("\n=== SUMMARY ===")
    rooms_with_elements = 0
    total_elements = 0
    
    for room_name, data in room_map.items():
        # Merge elements and boundingElements
        all_elements = data["elements"] + data["boundingElements"]
        data["allElements"] = all_elements
        
        if len(all_elements) > 0:
            rooms_with_elements += 1
            total_elements += len(all_elements)
            print(f"  {room_name}: {len(all_elements)} elements ({len(data['elements'])} contained, {len(data['boundingElements'])} boundary)")
    
    print(f"\nTotal: {rooms_with_elements} rooms with {total_elements} elements")
    
    return room_map

if __name__ == "__main__":
    ifc_path = "Renovation_corrected.ifc"
    if len(sys.argv) > 1:
        ifc_path = sys.argv[1]
    
    room_map = analyze_ifc_relationships(ifc_path)
    
    # Save simplified version
    output = {}
    for name, data in room_map.items():
        all_elems = data.get("allElements", data["elements"] + data.get("boundingElements", []))
        if len(all_elems) > 0:
            output[name] = {
                "globalId": data["globalId"],
                "name": data["name"],
                "longName": data["longName"],
                "storeyName": data.get("storeyName", ""),
                "elements": all_elems
            }
    
    with open("room_elements_map_v2.json", 'w') as f:
        json.dump(output, f, indent=2)
    
    print(f"\n✅ Saved to room_elements_map_v2.json")
