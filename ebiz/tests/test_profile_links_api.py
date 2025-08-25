from uuid import uuid4

from ebiz.models import ProfileLink
from users.models import User


async def test_list_profile_links(client, profile_with_links):
    resp = await client.get(f"/profiles/{profile_with_links.slug}/links/")

    assert resp.status_code == 200

    # Get the links from the database to compare UUIDs
    links = ProfileLink.objects.filter(profile=profile_with_links)
    link_dict = {link.name: link async for link in links}

    assert resp.json() == {
        "count": 2,
        "items": [
            {
                "uuid": str(link_dict["Wikipedia"].uuid),
                "name": "Wikipedia",
                "order": 1,
                "url": "https://en.wikipedia.org/wiki/Swamp",
            },
            {
                "uuid": str(link_dict["Wikipedia (other)"].uuid),
                "name": "Wikipedia (other)",
                "order": 2,
                "url": "https://en.wikipedia.org/wiki/Dragon",
            },
        ],
    }


async def test_create_profile_link(client, user, profile):
    data = {"name": "GitHub", "url": "https://github.com", "order": 1}

    resp = await client.post(f"/profiles/{profile.slug}/links/", json=data, user=user)
    assert resp.status_code == 201

    link = await ProfileLink.objects.aget(profile=profile, name="GitHub")

    assert resp.json() == {
        "uuid": str(link.uuid),
        "name": "GitHub",
        "url": "https://github.com",
        "order": 1,
    }


async def test_create_profile_link_anonymous(client, profile):
    data = {"name": "GitHub", "url": "https://github.com", "order": 1}

    resp = await client.post(f"/profiles/{profile.slug}/links/", json=data)

    assert resp.status_code == 401
    assert resp.json() == {"detail": "Unauthorized"}


async def test_create_profile_link_nonexistent_profile(client, user):
    data = {"name": "GitHub", "url": "https://github.com", "order": 1}

    resp = await client.post("/profiles/nonexistent/links/", json=data, user=user)

    assert resp.status_code == 404
    assert resp.json() == {"detail": "Profile not found"}


async def test_create_profile_link_other_user_profile(client, user, profile):
    other_user = await User.objects.acreate_user(email="other@twopalms.io", password="pw")  # pyright: ignore

    data = {"name": "GitHub", "url": "https://github.com", "order": 1}
    resp = await client.post(f"/profiles/{profile.slug}/links/", json=data, user=other_user)

    assert resp.status_code == 404
    assert resp.json() == {"detail": "Profile not found"}


async def test_delete_profile_link(client, user, profile_with_links):
    # Get one of the existing links
    link = await profile_with_links.links.afirst()

    resp = await client.delete(f"/profiles/{profile_with_links.slug}/links/{link.uuid}/", user=user)

    assert resp.status_code == 204

    # Verify the link was soft deleted
    await link.arefresh_from_db()
    assert link.deleted is True

    # Verify it no longer appears in the list
    resp = await client.get(f"/profiles/{profile_with_links.slug}/links/")
    assert resp.status_code == 200
    assert resp.json()["count"] == 1


async def test_delete_profile_link_anonymous(client, profile_with_links):
    link = await profile_with_links.links.afirst()

    resp = await client.delete(f"/profiles/{profile_with_links.slug}/links/{link.uuid}/")

    assert resp.status_code == 401
    assert resp.json() == {"detail": "Unauthorized"}


async def test_delete_profile_link_nonexistent(client, user, profile):
    fake_uuid = uuid4()

    resp = await client.delete(f"/profiles/{profile.slug}/links/{fake_uuid}/", user=user)

    assert resp.status_code == 404
    assert resp.json() == {"detail": "Profile link not found"}


async def test_delete_profile_link_other_user(client, user, profile_with_links):
    other_user = await User.objects.acreate_user(email="other@twopalms.io", password="pw")  # pyright: ignore
    link = await profile_with_links.links.afirst()

    resp = await client.delete(
        f"/profiles/{profile_with_links.slug}/links/{link.uuid}/", user=other_user
    )

    assert resp.status_code == 404
    assert resp.json() == {"detail": "Profile link not found"}


async def test_patch_profile_link(client, user, profile_with_links):
    link = await profile_with_links.links.afirst()

    data = {"name": "Updated Name", "url": "https://updated.com", "order": 5}

    resp = await client.patch(
        f"/profiles/{profile_with_links.slug}/links/{link.uuid}/", json=data, user=user
    )

    assert resp.status_code == 200

    # Refresh the link from the database to get updated values
    await link.arefresh_from_db()

    assert resp.json() == {
        "uuid": str(link.uuid),
        "name": "Updated Name",
        "url": "https://updated.com",
        "order": 5,
    }


async def test_patch_profile_link_partial(client, user, profile_with_links):
    link = await profile_with_links.links.afirst()

    original_name = link.name
    original_url = link.url

    data = {"order": 10}  # Only update the order

    resp = await client.patch(
        f"/profiles/{profile_with_links.slug}/links/{link.uuid}/", json=data, user=user
    )

    assert resp.status_code == 200

    # Refresh the link from the database
    await link.arefresh_from_db()

    assert resp.json() == {
        "uuid": str(link.uuid),
        "name": original_name,  # Should remain unchanged
        "url": original_url,  # Should remain unchanged
        "order": 10,  # Should be updated
    }


async def test_patch_profile_link_anonymous(client, profile_with_links):
    link = await profile_with_links.links.afirst()

    data = {"name": "Hacker Link"}

    resp = await client.patch(f"/profiles/{profile_with_links.slug}/links/{link.uuid}/", json=data)

    assert resp.status_code == 401
    assert resp.json() == {"detail": "Unauthorized"}


async def test_patch_profile_link_nonexistent(client, user, profile):
    from uuid import uuid4

    fake_uuid = uuid4()

    data = {"name": "New Name"}

    resp = await client.patch(f"/profiles/{profile.slug}/links/{fake_uuid}/", json=data, user=user)

    assert resp.status_code == 404
    assert resp.json() == {"detail": "Profile link not found"}


async def test_patch_profile_link_other_user(client, user, profile_with_links):
    other_user = await User.objects.acreate_user(email="other@twopalms.io", password="pw")  # pyright: ignore
    link = await profile_with_links.links.afirst()

    data = {"name": "Malicious Update"}

    resp = await client.patch(
        f"/profiles/{profile_with_links.slug}/links/{link.uuid}/", json=data, user=other_user
    )

    assert resp.status_code == 404
    assert resp.json() == {"detail": "Profile link not found"}


async def test_create_profile_link_quota_limit(client, user, profile, settings):
    settings.BIZZI_FREE_MAX_PROFILE_LINKS = 2

    # Create links up to the quota limit
    for i in range(settings.BIZZI_FREE_MAX_PROFILE_LINKS):
        await ProfileLink.objects.acreate(
            profile=profile, name=f"Link {i}", url=f"https://example{i}.com", order=i
        )

    # Try to create one more link which should exceed the quota
    data = {"name": "Over Quota Link", "url": "https://overquota.com", "order": 999}

    resp = await client.post(f"/profiles/{profile.slug}/links/", json=data, user=user)

    assert resp.status_code == 403
    assert resp.json() == {"detail": f"Max links allowed: {settings.BIZZI_FREE_MAX_PROFILE_LINKS}"}
