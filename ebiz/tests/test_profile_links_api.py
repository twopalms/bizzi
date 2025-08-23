async def test_list_profile_links(client, profile_with_links):
    resp = await client.get(f"/profiles/{profile_with_links.slug}/links/")

    assert resp.status_code == 200
    assert resp.json() == {
        "count": 2,
        "items": [
            {"name": "Wikipedia", "order": 1, "url": "https://en.wikipedia.org/wiki/Swamp"},
            {
                "name": "Wikipedia (other)",
                "order": 2,
                "url": "https://en.wikipedia.org/wiki/Dragon",
            },
        ],
    }
