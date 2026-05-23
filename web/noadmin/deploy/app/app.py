import os

from flask import Flask, Response, abort, render_template, request


app = Flask(__name__)
FLAG = os.getenv("FLAG", "GOCTF{dev_flag}")

BRANCHES = [
    {
        "code": "MSK-HUB",
        "name": "Moonberry Central",
        "city": "Moscow",
        "timezone": "Europe/Moscow",
        "mode": "truck",
        "status": "online",
        "last_sync": "2026-04-30 00:14 UTC",
        "scanner_profile": "sunny-yellow",
    },
    {
        "code": "LED-NORTH",
        "name": "Northwind Nest",
        "city": "Saint Petersburg",
        "timezone": "Europe/Moscow",
        "mode": "rail",
        "status": "online",
        "last_sync": "2026-04-30 00:10 UTC",
        "scanner_profile": "mint-spark",
    },
    {
        "code": "KZN-VOLGA",
        "name": "Volga Bubble Yard",
        "city": "Kazan",
        "timezone": "Europe/Moscow",
        "mode": "truck",
        "status": "degraded",
        "last_sync": "2026-04-29 23:51 UTC",
        "scanner_profile": "sunny-yellow",
    },
]

SHIPMENTS = [
    {
        "id": "PF-10428",
        "customer": "orel-industries",
        "sender": "Orel Industries",
        "recipient": "Northwind Nest",
        "route": "MSK-HUB -> LED-NORTH",
        "status": "sorting",
        "eta": "2026-05-01 11:30 UTC",
        "branch": "MSK-HUB",
        "scanner": "sunny-yellow",
        "weight": "214 kg",
        "service_level": "priority",
        "events": [
            "00:13 UTC - parcel card stamped at Moonberry Central",
            "00:07 UTC - confetti sorter passed the morning check",
            "23:55 UTC - crate rolled onto the sparkle lane",
        ],
    },
    {
        "id": "PF-10431",
        "customer": "volna-retail",
        "sender": "Volna Retail",
        "recipient": "Volga Bubble Yard",
        "route": "MSK-HUB -> KZN-VOLGA",
        "status": "in_transit",
        "eta": "2026-05-01 18:10 UTC",
        "branch": "MSK-HUB",
        "scanner": "mint-spark",
        "weight": "92 kg",
        "service_level": "standard",
        "events": [
            "00:02 UTC - wagon left the rainbow ramp",
            "23:30 UTC - sticker bundle tied with blue ribbon",
            "23:18 UTC - bubble-check finished",
        ],
    },
    {
        "id": "PF-10444",
        "customer": "north-quarry",
        "sender": "North Quarry",
        "recipient": "Moonberry Central",
        "route": "LED-NORTH -> MSK-HUB",
        "status": "exception",
        "eta": "manual_review",
        "branch": "LED-NORTH",
        "scanner": "sunny-yellow",
        "weight": "408 kg",
        "service_level": "priority",
        "events": [
            "00:05 UTC - glitter label did not match the crate card",
            "23:58 UTC - parcel parked in the puzzle corner",
            "23:42 UTC - scrapbook entry copied into the board",
        ],
    },
]

ANNOUNCEMENTS = [
    {
        "title": "Raincoat Parade Tonight",
        "body": "The evening wagon check starts at 02:30 UTC, right after the cocoa cart closes.",
    },
    {
        "title": "Sticker Roll Refill",
        "body": "Bright yellow label guns are back in stock for the weekend rush.",
    },
    {
        "title": "Marshmallow Route Reminder",
        "body": "Please keep oversized plush crates on the painted blue lanes near the loading stage.",
    },
]

INCIDENTS = [
    {
        "id": "INC-781",
        "severity": "low",
        "branch": "KZN-VOLGA",
        "summary": "Bubble labels arrived smudged after a rainy handoff",
        "state": "monitoring",
    },
    {
        "id": "INC-782",
        "severity": "medium",
        "branch": "LED-NORTH",
        "summary": "A kite-shaped parcel needs a second packing check",
        "state": "triage",
    },
]


def get_branch(branch_code: str) -> dict:
    for branch in BRANCHES:
        if branch["code"] == branch_code:
            return branch
    abort(404)


def get_shipment(shipment_id: str) -> dict:
    for shipment in SHIPMENTS:
        if shipment["id"] == shipment_id:
            return shipment
    abort(404)


@app.context_processor
def inject_globals():
    is_admin = request.path.startswith("/admin")
    return {
        "is_admin": is_admin,
        "site_brand": "Crimson Control Spire" if is_admin else "Parcel Pals Clubhouse",
        "nav_links": [
            ("Overlook", "/admin") if is_admin else ("Clubhouse", "/"),
            ("War Board", "/admin/ops") if is_admin else ("Treasure Search", "/search"),
            ("Fault Queue", "/admin/incidents") if is_admin else ("Stops", "/branches"),
            ("Black Ledger", "/admin/audits") if is_admin else ("Oops Board", "/incidents"),
            ("Notes", "/announcements") if not is_admin else ("Public Mask", "/"),
        ]
    }


@app.get("/")
def index():
    return render_template(
        "index.html",
        shipments=SHIPMENTS,
        branches=BRANCHES,
        incidents=INCIDENTS,
        announcements=ANNOUNCEMENTS[:2],
    )


@app.get("/robots.txt")
def robots():
    body = "User-agent: *\nAllow: /\n"
    return Response(body, mimetype="text/plain")


@app.get("/blocked")
def blocked():
    return render_template("blocked.html"), 200


@app.get("/announcements")
def announcements():
    return render_template("announcements.html", announcements=ANNOUNCEMENTS)


@app.get("/branches")
def branches():
    return render_template("branches.html", branches=BRANCHES)


@app.get("/branches/<branch_code>")
def branch_detail(branch_code: str):
    branch = get_branch(branch_code)
    shipments = [item for item in SHIPMENTS if item["branch"] == branch_code]
    incidents = [item for item in INCIDENTS if item["branch"] == branch_code]
    return render_template(
        "branch_detail.html",
        branch=branch,
        shipments=shipments,
        incidents=incidents,
    )


@app.get("/search")
def search():
    query = request.args.get("q", "").strip()
    results = []
    if query:
        needle = query.lower()
        results = [
            item
            for item in SHIPMENTS
            if needle in item["id"].lower()
            or needle in item["customer"].lower()
            or needle in item["route"].lower()
            or needle in item["scanner"].lower()
            or needle in item["branch"].lower()
        ]
    return render_template("search.html", query=query, results=results)


@app.get("/shipments/<shipment_id>")
def shipment_detail(shipment_id: str):
    shipment = get_shipment(shipment_id)
    branch = get_branch(shipment["branch"])
    return render_template("shipment_detail.html", shipment=shipment, branch=branch)


@app.get("/incidents")
def incidents():
    return render_template("incidents.html", incidents=INCIDENTS)


@app.get("/admin")
def admin():
    return render_template("admin.html")


@app.get("/admin/ops")
def admin_ops():
    return render_template(
        "admin_ops.html",
        branches=BRANCHES,
        incidents=INCIDENTS,
        shipments=SHIPMENTS,
    )


@app.get("/admin/incidents")
def admin_incidents():
    return render_template("admin_incidents.html", incidents=INCIDENTS)


@app.get("/admin/audits")
def admin_audits():
    return render_template("admin_audits.html")


@app.get("/admin/audits/latest.txt")
def admin_audit_latest():
    body = (
        "ParcelFlow nightly audit export\n"
        "generated-by=ops-audit\n"
        "visibility=internal\n"
        "channel=operator-plane\n"
        f"note={FLAG}\n"
    )
    return Response(body, mimetype="text/plain")
