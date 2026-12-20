from django.contrib.auth.models import User
from django.test import TestCase

from api.models import (
    AccessCode,
    GeographicArea,
    Organization,
    OrganizationMembership,
    OrgCategory,
    ResourceType,
)
from api.nc_democratic_parties import create_nc_democratic_parties, party_code, party_name


class NcDemocraticPartySeedTests(TestCase):
    def setUp(self):
        ResourceType.objects.get_or_create(
            slug="organization", defaults={"name": "Organization", "is_active": True}
        )
        us = GeographicArea.objects.create(
            name="United States",
            slug="united-states",
            area_type=GeographicArea.AreaType.COUNTRY,
            country_code="US",
        )
        self.nc = GeographicArea.objects.create(
            name="North Carolina",
            slug="north-carolina",
            area_type=GeographicArea.AreaType.ADMIN1,
            parent=us,
            country_code="US",
            external_code="NC",
        )
        for name, slug in (
            ("Forsyth County", "forsyth-county"),
            ("New Hanover County", "new-hanover-county"),
        ):
            GeographicArea.objects.create(
                name=name,
                slug=slug,
                area_type=GeographicArea.AreaType.ADMIN2,
                parent=self.nc,
                country_code="US",
            )
        political = OrgCategory.objects.create(name="Political", slug="political")
        OrgCategory.objects.create(name="Parties", slug="parties", parent=political)
        self.owner = User.objects.create_user(username="nputi", password="pass")

    def test_names_and_codes(self):
        self.assertEqual(party_name("Forsyth County"), "Democratic Party of Forsyth County, NC")
        self.assertEqual(party_code("Forsyth County"), "DemocraticPartyForsythNC")
        self.assertEqual(party_code("New Hanover County"), "DemocraticPartyNewHanoverNC")

    def test_creates_one_org_per_county(self):
        result = create_nc_democratic_parties(owner=self.owner)
        self.assertEqual(len(result["created"]), 2)
        org = Organization.objects.get(name="Democratic Party of Forsyth County, NC")
        self.assertTrue(
            OrganizationMembership.objects.filter(
                organization=org,
                user=self.owner,
                role=OrganizationMembership.Role.OWNER,
            ).exists()
        )
        self.assertEqual(org.service_area.name, "Forsyth County")
        self.assertEqual(org.primary_subcategory.slug, "parties")
        self.assertTrue(
            AccessCode.objects.filter(
                organization=org, code="DEMOCRATICPARTYFORSYTHNC", is_primary=True
            ).exists()
        )
        again = create_nc_democratic_parties(owner=self.owner)
        self.assertEqual(len(again["created"]), 0)
        self.assertEqual(len(again["skipped"]), 2)
        self.assertEqual(
            OrganizationMembership.objects.filter(
                user=self.owner, role=OrganizationMembership.Role.OWNER
            ).count(),
            2,
        )
