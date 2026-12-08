import logging
import os

import httpx

logger = logging.getLogger(__name__)

# REST Countries API v5.
# The demo key works for testing. Set REST_COUNTRIES_API_KEY to your own key
# when you have one.
COUNTRIES_API_BASE_URL = "https://api.restcountries.com/countries/v5"
COUNTRIES_API_KEY = os.getenv("REST_COUNTRIES_API_KEY", "rc_live_demo")

COUNTRY_RESPONSE_FIELDS = ",".join(
    [
        "names.common",
        "names.official",
        "codes.alpha_2",
        "codes.alpha_3",
        "capitals",
        "region",
        "subregion",
        "population",
        "flag.emoji",
    ]
)


def country_information(country: str) -> dict:
    """
    Find a country by its name or ISO code using REST Countries API v5.

    REST Countries v5 returns matching records under data.objects.
    """
    country = str(country).strip()
    if not country:
        raise ValueError("Please provide a country name or ISO code.")

    params = {
        "q": country,
        "limit": 10,
        "response_fields": COUNTRY_RESPONSE_FIELDS,
    }
    headers = {"Authorization": f"Bearer {COUNTRIES_API_KEY}"}

    logger.info(
        "COUNTRY API REQUEST | base_url=%s | query=%s",
        COUNTRIES_API_BASE_URL,
        country,
    )

    try:
        response = httpx.get(
            COUNTRIES_API_BASE_URL,
            params=params,
            headers=headers,
            timeout=20.0,
        )
        response.raise_for_status()
        payload = response.json()
    except httpx.HTTPStatusError as exc:
        logger.error(
            "COUNTRY API HTTP ERROR | status=%s | body=%s",
            exc.response.status_code,
            exc.response.text[:500],
        )
        raise RuntimeError(
            f"Country service returned HTTP {exc.response.status_code}."
        ) from exc
    except httpx.RequestError as exc:
        logger.exception("COUNTRY API CONNECTION ERROR")
        raise RuntimeError(f"Could not connect to the country service: {exc}") from exc
    except ValueError as exc:
        logger.exception("COUNTRY API INVALID JSON")
        raise RuntimeError("Country service returned an invalid response.") from exc

    if isinstance(payload, dict) and payload.get("errors"):
        errors = payload["errors"]
        logger.warning("COUNTRY API ERROR RESPONSE | errors=%s", errors)
        raise RuntimeError(str(errors))

    country_records = (
        payload.get("data", {}).get("objects", [])
        if isinstance(payload, dict)
        else []
    )

    if not country_records:
        logger.info("COUNTRY NOT FOUND | query=%s", country)
        return {"error": f"No country found for '{country}'."}

    query_normalized = country.casefold()

    # Prefer an exact match by common/official name or ISO code. If the API
    # returns only a substring match, use its first ranked result.
    selected = country_records[0]
    for record in country_records:
        names = record.get("names") or {}
        codes = record.get("codes") or {}
        candidates = [
            names.get("common", ""),
            names.get("official", ""),
            codes.get("alpha_2", ""),
            codes.get("alpha_3", ""),
        ]
        if any(str(value).casefold() == query_normalized for value in candidates if value):
            selected = record
            break

    names = selected.get("names") or {}
    codes = selected.get("codes") or {}

    result = {
        "name": names.get("common"),
        "official_name": names.get("official"),
        "alpha_2": codes.get("alpha_2"),
        "alpha_3": codes.get("alpha_3"),
        "capital": selected.get("capitals", []),
        "region": selected.get("region"),
        "subregion": selected.get("subregion"),
        "population": selected.get("population"),
        "flag": (selected.get("flag") or {}).get("emoji"),
    }

    logger.info(
        "COUNTRY LOOKUP COMPLETED | query=%s | matched_country=%s | alpha_2=%s",
        country,
        result["name"],
        result["alpha_2"],
    )
    return result
