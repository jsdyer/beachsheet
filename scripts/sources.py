"""Publisher endpoints, licences and advisory links for the archived measurements."""
TORONTO = "https://ckan0.cf.opendata.inter.prod-toronto.ca"
TOR_PACKAGE = TORONTO + "/api/3/action/package_show?id=toronto-beaches-water-quality"
HRM_LAYER = "https://services2.arcgis.com/11XBiaBYA9Ep0yNJ/arcgis/rest/services/Beach_Water_Quality/FeatureServer/1"
SOURCES = {
    "Toronto": {
        "publisher": "City of Toronto", "dataset": "Toronto Beaches Water Quality",
        "source": "https://open.toronto.ca/dataset/toronto-beaches-water-quality/",
        "license": "https://open.toronto.ca/open-data-licence/",
        "advisory": "https://www.toronto.ca/explore-enjoy/parks-recreation/places-spaces/beaches-gardens-attractions/beaches/",
    },
    "Halifax": {
        "publisher": "Halifax Regional Municipality", "dataset": "Beach Water Quality",
        "source": "https://www.arcgis.com/home/item.html?id=68567ac8da7f49eea4af051d23ce18d7",
        "license": "https://data-hrm.hub.arcgis.com/pages/open-data-licence",
        "advisory": "https://www.halifax.ca/parks-recreation/programs-activities/swimming/supervised-beaches-outdoor-pools-splash-pads",
    },
}
