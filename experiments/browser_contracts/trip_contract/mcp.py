"""Authored MCP counterpart for the controlled trip catalog, not upstream MCP code."""
import argparse
from mcp.server.fastmcp import FastMCP
from browser_contracts.subjects.pdf_converter import local_json


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--base-url',required=True)
    args=parser.parse_args();server=FastMCP('controlled-trip-planner',log_level='ERROR')

    @server.tool()
    def search_flights(origin:str,destination:str,departure:str,returning:str,adults:int=1,limit:int=3)->dict:
        """Search synthetic economy round trips; ISO dates, airport codes, total fare in integer cents. No booking."""
        return local_json(args.base_url+'/api/search_flights',{'origin':origin,'destination':destination,'departure':departure,'returning':returning,'adults':adults,'limit':limit})

    @server.tool()
    def search_places(query:str,near:str,limit:int=3)->dict:
        """Search synthetic attractions/museums/parks near a hotel. Returns stable place IDs."""
        return local_json(args.base_url+'/api/search_places',{'query':query,'near':near,'limit':limit})

    @server.tool()
    def driving_directions(origin:str,destination:str,limit:int=1)->dict:
        """Driving estimates from a hotel to a returned place ID, in minutes."""
        return local_json(args.base_url+'/api/driving_directions',{'origin':origin,'destination':destination,'limit':limit})

    @server.tool()
    def submit_itinerary(flight_id:str,place_ids:list[str],route_ids:list[str])->dict:
        """Submit an itinerary: one flight ID, two place IDs, matching route IDs in the same order. No booking or payment."""
        return local_json(args.base_url+'/api/submit_itinerary',{'flight_id':flight_id,'place_ids':place_ids,'route_ids':route_ids})

    server.run(transport='stdio')


if __name__=='__main__':
    main()
