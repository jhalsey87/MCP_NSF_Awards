#!/usr/bin/env python3
"""
NSF Awards API MCP Server

This MCP server provides access to the NSF Awards API for searching and retrieving
information about NSF-funded research projects.
"""

import json
import logging
from datetime import datetime, timedelta
from typing import Any, Optional
from collections import defaultdict
import requests
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("nsf-awards-mcp")

# NSF Awards API configuration
NSF_API_BASE_URL = "https://api.nsf.gov/services/v1"
NSF_API_TIMEOUT = 30

app = Server("nsf-awards-server")


def make_nsf_api_request(endpoint: str, params: dict = None) -> dict:
    """Make a request to the NSF Awards API."""
    url = f"{NSF_API_BASE_URL}/{endpoint}"

    try:
        response = requests.get(
            url,
            params=params,
            timeout=NSF_API_TIMEOUT
        )
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        logger.error(f"API request failed: {e}")
        raise Exception(f"NSF Awards API error: {str(e)}")


@app.list_tools()
async def list_tools() -> list[Tool]:
    """List available tools for the NSF Awards API."""
    return [
        Tool(
            name="search_awards",
            description="""Search for NSF-funded awards using various criteria.

            You can search by:
            - Keywords in title, abstract, or both
            - Award dates and date ranges
            - Funding amounts
            - Organization names and locations
            - Principal investigator names
            - Program officer names
            - Directorate and division codes
            - Award IDs
            - Award status (active/expired)

            Returns award information including funding details, organizations, and abstracts.
            Note: Maximum 3000 results per query, 25 results per page.""",
            inputSchema={
                "type": "object",
                "properties": {
                    "keyword": {
                        "type": "string",
                        "description": "Search keywords (supports Boolean operators: AND, OR, NOT)"
                    },
                    "awardId": {
                        "type": "string",
                        "description": "Specific award ID"
                    },
                    "piName": {
                        "type": "string",
                        "description": "Principal investigator name (last,first or partial)"
                    },
                    "agency": {
                        "type": "string",
                        "description": "NSF directorate code (e.g., 'CSE', 'BIO', 'ENG')"
                    },
                    "awardeeOrganization": {
                        "type": "string",
                        "description": "Awardee organization name"
                    },
                    "awardeeStateCode": {
                        "type": "string",
                        "description": "Two-letter state code (e.g., 'CA', 'NY')"
                    },
                    "startDateStart": {
                        "type": "string",
                        "description": "Start date range beginning (MM/DD/YYYY)"
                    },
                    "startDateEnd": {
                        "type": "string",
                        "description": "Start date range end (MM/DD/YYYY)"
                    },
                    "expDateStart": {
                        "type": "string",
                        "description": "Expiration date range beginning (MM/DD/YYYY)"
                    },
                    "expDateEnd": {
                        "type": "string",
                        "description": "Expiration date range end (MM/DD/YYYY)"
                    },
                    "fundProgramName": {
                        "type": "string",
                        "description": "Funding program name"
                    },
                    "awardeeName": {
                        "type": "string",
                        "description": "Name of the awardee"
                    },
                    "offset": {
                        "type": "integer",
                        "description": "Pagination offset (default: 0)",
                        "default": 0
                    },
                    "printFields": {
                        "type": "string",
                        "description": "Comma-separated list of fields to return (e.g., 'id,title,fundsObligatedAmt')"
                    }
                }
            }
        ),
        Tool(
            name="get_award_details",
            description="""Get detailed information about a specific NSF award by its ID.

            Returns comprehensive award data including:
            - Full award information
            - Principal investigators
            - Organization details
            - Funding amounts and dates
            - Abstract and project description
            - Program information""",
            inputSchema={
                "type": "object",
                "properties": {
                    "award_id": {
                        "type": "string",
                        "description": "NSF Award ID (e.g., '2000001')"
                    }
                },
                "required": ["award_id"]
            }
        ),
        Tool(
            name="get_project_outcomes",
            description="""Get project outcomes for a specific NSF award.

            Returns public outcomes and results from completed NSF-funded projects.""",
            inputSchema={
                "type": "object",
                "properties": {
                    "award_id": {
                        "type": "string",
                        "description": "NSF Award ID"
                    }
                },
                "required": ["award_id"]
            }
        ),
        Tool(
            name="search_awards_light",
            description="""Lightweight version of search_awards that returns minimal fields.

            Use this when you need to process many results or only need basic information.
            Returns only: id, title, fundsObligatedAmt, startDate, expDate, awardeeName, piFirstName, piLastName.

            Same search criteria as search_awards.""",
            inputSchema={
                "type": "object",
                "properties": {
                    "keyword": {
                        "type": "string",
                        "description": "Search keywords (supports Boolean operators: AND, OR, NOT)"
                    },
                    "awardId": {
                        "type": "string",
                        "description": "Specific award ID"
                    },
                    "piName": {
                        "type": "string",
                        "description": "Principal investigator name"
                    },
                    "agency": {
                        "type": "string",
                        "description": "NSF directorate code"
                    },
                    "awardeeOrganization": {
                        "type": "string",
                        "description": "Awardee organization name"
                    },
                    "awardeeStateCode": {
                        "type": "string",
                        "description": "Two-letter state code"
                    },
                    "startDateStart": {
                        "type": "string",
                        "description": "Start date range beginning (MM/DD/YYYY)"
                    },
                    "startDateEnd": {
                        "type": "string",
                        "description": "Start date range end (MM/DD/YYYY)"
                    },
                    "expDateStart": {
                        "type": "string",
                        "description": "Expiration date range beginning (MM/DD/YYYY)"
                    },
                    "expDateEnd": {
                        "type": "string",
                        "description": "Expiration date range end (MM/DD/YYYY)"
                    },
                    "fundProgramName": {
                        "type": "string",
                        "description": "Funding program name"
                    },
                    "offset": {
                        "type": "integer",
                        "description": "Pagination offset (default: 0)",
                        "default": 0
                    }
                }
            }
        ),
        Tool(
            name="analyze_award_trends",
            description="""Analyze trends in NSF-funded research by fetching and summarizing data server-side.

            This tool is designed for large-scale analysis that would exceed context limits if done client-side.
            It fetches awards matching your criteria, then aggregates and summarizes the data before returning.

            Returns:
            - Total awards and funding amounts
            - Distribution by directorate/agency
            - Top organizations by funding
            - Funding trends over time
            - Common research themes (from award titles)

            Use this when you need to understand patterns across many awards without loading full details.
            Note: Limited to 3000 awards per query due to NSF API constraints.""",
            inputSchema={
                "type": "object",
                "properties": {
                    "keyword": {
                        "type": "string",
                        "description": "Search keywords"
                    },
                    "agency": {
                        "type": "string",
                        "description": "NSF directorate code"
                    },
                    "startDateStart": {
                        "type": "string",
                        "description": "Start date range beginning (MM/DD/YYYY)"
                    },
                    "startDateEnd": {
                        "type": "string",
                        "description": "Start date range end (MM/DD/YYYY)"
                    },
                    "awardeeStateCode": {
                        "type": "string",
                        "description": "Two-letter state code"
                    },
                    "max_awards": {
                        "type": "integer",
                        "description": "Maximum number of awards to analyze (default: 1000, max: 3000)",
                        "default": 1000
                    }
                }
            }
        )
    ]


@app.call_tool()
async def call_tool(name: str, arguments: Any) -> list[TextContent]:
    """Handle tool calls for NSF Awards API operations."""

    try:
        if name == "search_awards":
            result = await search_awards(arguments)
        elif name == "get_award_details":
            result = await get_award_details(arguments)
        elif name == "get_project_outcomes":
            result = await get_project_outcomes(arguments)
        elif name == "search_awards_light":
            result = await search_awards_light(arguments)
        elif name == "analyze_award_trends":
            result = await analyze_award_trends(arguments)
        else:
            raise ValueError(f"Unknown tool: {name}")

        return [TextContent(type="text", text=json.dumps(result, indent=2))]

    except Exception as e:
        logger.error(f"Tool execution error: {e}")
        return [TextContent(type="text", text=f"Error: {str(e)}")]


async def search_awards(args: dict) -> dict:
    """Search for NSF awards based on various criteria."""
    params = {}

    # Build parameters from arguments
    if args.get("keyword"):
        params["keyword"] = args["keyword"]

    if args.get("awardId"):
        params["id"] = args["awardId"]

    if args.get("piName"):
        params["piName"] = args["piName"]

    if args.get("agency"):
        params["agency"] = args["agency"]

    if args.get("awardeeOrganization"):
        params["awardeeOrganization"] = args["awardeeOrganization"]

    if args.get("awardeeStateCode"):
        params["awardeeStateCode"] = args["awardeeStateCode"]

    if args.get("startDateStart"):
        params["startDateStart"] = args["startDateStart"]

    if args.get("startDateEnd"):
        params["startDateEnd"] = args["startDateEnd"]

    if args.get("expDateStart"):
        params["expDateStart"] = args["expDateStart"]

    if args.get("expDateEnd"):
        params["expDateEnd"] = args["expDateEnd"]

    if args.get("fundProgramName"):
        params["fundProgramName"] = args["fundProgramName"]

    if args.get("awardeeName"):
        params["awardeeName"] = args["awardeeName"]

    if args.get("printFields"):
        params["printFields"] = args["printFields"]

    params["offset"] = args.get("offset", 0)

    return make_nsf_api_request("awards.json", params)


async def get_award_details(args: dict) -> dict:
    """Get detailed information about a specific award."""
    award_id = args["award_id"]
    return make_nsf_api_request(f"awards/{award_id}.json")


async def get_project_outcomes(args: dict) -> dict:
    """Get project outcomes for a specific award."""
    award_id = args["award_id"]
    return make_nsf_api_request(f"awards/{award_id}/projectoutcomes.json")


async def search_awards_light(args: dict) -> dict:
    """Lightweight search for NSF awards with minimal fields."""
    params = {}

    # Build parameters (same as search_awards)
    if args.get("keyword"):
        params["keyword"] = args["keyword"]

    if args.get("awardId"):
        params["id"] = args["awardId"]

    if args.get("piName"):
        params["piName"] = args["piName"]

    if args.get("agency"):
        params["agency"] = args["agency"]

    if args.get("awardeeOrganization"):
        params["awardeeOrganization"] = args["awardeeOrganization"]

    if args.get("awardeeStateCode"):
        params["awardeeStateCode"] = args["awardeeStateCode"]

    if args.get("startDateStart"):
        params["startDateStart"] = args["startDateStart"]

    if args.get("startDateEnd"):
        params["startDateEnd"] = args["startDateEnd"]

    if args.get("expDateStart"):
        params["expDateStart"] = args["expDateStart"]

    if args.get("expDateEnd"):
        params["expDateEnd"] = args["expDateEnd"]

    if args.get("fundProgramName"):
        params["fundProgramName"] = args["fundProgramName"]

    params["offset"] = args.get("offset", 0)

    # Request only essential fields
    params["printFields"] = "id,title,fundsObligatedAmt,startDate,expDate,awardeeName,piFirstName,piLastName"

    return make_nsf_api_request("awards.json", params)


async def analyze_award_trends(args: dict) -> dict:
    """Analyze trends in NSF research by aggregating data server-side."""
    params = {}

    # Build search parameters
    if args.get("keyword"):
        params["keyword"] = args["keyword"]

    if args.get("agency"):
        params["agency"] = args["agency"]

    if args.get("startDateStart"):
        params["startDateStart"] = args["startDateStart"]

    if args.get("startDateEnd"):
        params["startDateEnd"] = args["startDateEnd"]

    if args.get("awardeeStateCode"):
        params["awardeeStateCode"] = args["awardeeStateCode"]

    # Request minimal fields for analysis
    params["printFields"] = "id,title,fundsObligatedAmt,startDate,expDate,awardeeName,agency,date"

    # Fetch data in batches (NSF API returns 25 per page by default, max 3000 total)
    max_awards = min(args.get("max_awards", 1000), 3000)
    batch_size = 25
    all_awards = []

    for offset in range(0, max_awards, batch_size):
        params["offset"] = offset

        response = make_nsf_api_request("awards.json", params)
        awards = response.get("response", {}).get("award", [])

        if not awards:
            break

        all_awards.extend(awards)

        # Check if we've reached the end
        if len(awards) < batch_size:
            break

    # Aggregate data
    total_awards = len(all_awards)
    total_funding = sum(float(a.get("fundsObligatedAmt", 0) or 0) for a in all_awards)

    # By agency/directorate
    by_agency = defaultdict(lambda: {"count": 0, "funding": 0})
    for a in all_awards:
        agency = a.get("agency", "Unknown")
        by_agency[agency]["count"] += 1
        by_agency[agency]["funding"] += float(a.get("fundsObligatedAmt", 0) or 0)

    # By organization
    by_org = defaultdict(lambda: {"count": 0, "funding": 0})
    for a in all_awards:
        org = a.get("awardeeName", "Unknown")
        by_org[org]["count"] += 1
        by_org[org]["funding"] += float(a.get("fundsObligatedAmt", 0) or 0)

    # Top 10 organizations by funding
    top_orgs = sorted(by_org.items(), key=lambda x: x[1]["funding"], reverse=True)[:10]

    # By year (extract from startDate)
    by_year = defaultdict(lambda: {"count": 0, "funding": 0})
    for a in all_awards:
        start_date = a.get("startDate", "")
        if start_date:
            try:
                # startDate format: MM/DD/YYYY
                year = start_date.split("/")[-1] if "/" in start_date else "Unknown"
                by_year[year]["count"] += 1
                by_year[year]["funding"] += float(a.get("fundsObligatedAmt", 0) or 0)
            except:
                by_year["Unknown"]["count"] += 1
                by_year["Unknown"]["funding"] += float(a.get("fundsObligatedAmt", 0) or 0)

    # Extract common themes from titles
    title_words = defaultdict(int)
    stop_words = {'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for',
                  'of', 'with', 'by', 'from', 'as', 'is', 'was', 'are', 'were', 'been',
                  'be', 'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would',
                  'could', 'should', 'may', 'might', 'can', 'using', 'through'}

    for a in all_awards:
        title = a.get("title", "").lower()
        words = title.split()
        for word in words:
            # Clean word
            word = ''.join(c for c in word if c.isalnum())
            if len(word) > 3 and word not in stop_words:
                title_words[word] += 1

    common_themes = sorted(title_words.items(), key=lambda x: x[1], reverse=True)[:20]

    return {
        "summary": {
            "total_awards": total_awards,
            "total_funding": total_funding,
            "average_award": total_funding / total_awards if total_awards > 0 else 0,
            "date_range": {
                "from": args.get("startDateStart", "Not specified"),
                "to": args.get("startDateEnd", "Not specified")
            }
        },
        "by_agency": dict(sorted(by_agency.items(), key=lambda x: x[1]["funding"], reverse=True)),
        "top_organizations": [
            {
                "name": org,
                "awards": data["count"],
                "total_funding": data["funding"]
            }
            for org, data in top_orgs
        ],
        "by_year": dict(sorted(by_year.items())),
        "common_themes": [
            {"word": word, "frequency": count}
            for word, count in common_themes
        ],
        "note": f"Analysis based on {total_awards} awards (requested max: {max_awards}, API limit: 3000)"
    }


async def main():
    """Run the MCP server."""
    logger.info("Starting NSF Awards MCP Server...")
    async with stdio_server() as (read_stream, write_stream):
        await app.run(read_stream, write_stream, app.create_initialization_options())


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
