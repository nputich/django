"""North Carolina county Democratic Party organizations."""

from __future__ import annotations

import re

from django.db import transaction

from .directory_placement import apply_directory_placement
from .models import GeographicArea, Organization, OrganizationMembership, OrgCategory
from .org_access import assign_community_code
from .organization_create import unique_organization_public_username, unique_organization_slug


def county_token(county_name: str) -> str:
    """Forsyth County → Forsyth; New Hanover County → NewHanover."""
    base = re.sub(r"\s+County$", "", (county_name or "").strip(), flags=re.IGNORECASE)
    parts = re.findall(r"[A-Za-z0-9]+", base)
    return "".join(part[:1].upper() + part[1:] for part in parts)


def party_name(county_name: str) -> str:
    label = (county_name or "").strip()
    if not re.search(r"\bCounty$", label, flags=re.IGNORECASE):
        label = f"{label} County"
    return f"Democratic Party of {label}, NC"


def party_code(county_name: str) -> str:
    return f"DemocraticParty{county_token(county_name)}NC"


def nc_counties():
    nc = GeographicArea.objects.filter(
        area_type=GeographicArea.AreaType.ADMIN1,
        country_code="US",
        external_code="NC",
        is_active=True,
    ).first()
    if nc is None:
        nc = GeographicArea.objects.filter(
            area_type=GeographicArea.AreaType.ADMIN1,
            slug="north-carolina",
            is_active=True,
        ).first()
    if nc is None:
        raise LookupError("North Carolina is not in the geographic directory. Run seed_directory_data.")
    counties = GeographicArea.objects.filter(
        parent=nc,
        area_type=GeographicArea.AreaType.ADMIN2,
        is_active=True,
    ).order_by("name")
    if not counties.exists():
        raise LookupError("No North Carolina counties are seeded. Run seed_directory_data.")
    return nc, counties


@transaction.atomic
def create_nc_democratic_parties(*, owner) -> dict:
    nc, counties = nc_counties()
    country = nc.parent
    parties = OrgCategory.objects.filter(
        slug="parties",
        parent__slug="political",
        is_active=True,
    ).first()
    if parties is None:
        raise LookupError("Directory subcategory Political / Parties is missing. Run seed_directory_data.")

    created = []
    skipped = []
    for county in counties:
        name = party_name(county.name)
        code = party_code(county.name)
        slug = unique_organization_slug(name)
        existing = Organization.objects.filter(slug=slug).first()
        if existing is None:
            existing = Organization.objects.filter(name__iexact=name).first()
        if existing is not None:
            OrganizationMembership.objects.update_or_create(
                organization=existing,
                user=owner,
                defaults={"role": OrganizationMembership.Role.OWNER},
            )
            skipped.append({"name": existing.name, "slug": existing.slug, "code": code})
            continue

        org = Organization.objects.create(
            name=name,
            slug=slug,
            public_username=unique_organization_public_username(code),
            description=f"County party organization for {county.name}, North Carolina.",
            state="NC",
            is_active=True,
            status=Organization.Status.ACTIVE,
        )
        OrganizationMembership.objects.create(
            organization=org,
            user=owner,
            role=OrganizationMembership.Role.OWNER,
        )
        assign_community_code(org, community_code=code)
        apply_directory_placement(
            org,
            geographic_scope=Organization.GeographicScope.LOCAL,
            primary_subcategory_id=parties.id,
            country_id=country.id if country else None,
            state_id=nc.id,
            county_id=county.id,
        )
        created.append({"name": org.name, "slug": org.slug, "code": code.upper()})
    return {"created": created, "skipped": skipped}
