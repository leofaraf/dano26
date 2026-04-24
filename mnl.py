# pip install pyrogram tgcrypto openpyxl

import asyncio
from pyrogram import Client, errors
from openpyxl import Workbook

API_ID = 24933004
API_HASH = "0bac01ab44286f9ba2a19759a484d9b3"

SESSION_NAME = "my_account"

TARGET_GROUP = -1003996047539

CHECK_GROUPS_A = {
    -1002954386029
}

CHECK_GROUPS_B = {
    -1002457163399,
    -1002332445916
}

USER_LIMIT = 0  # 0 = no limit
OUTPUT_FILE = "telegram_results.xlsx"


async def resolve_group_ids(app, group_ids, label):
    resolved = set()

    for gid in group_ids:
        try:
            chat = await app.get_chat(gid)
            resolved.add(chat.id)
            print(f"{label}: OK {chat.title} {chat.id}")
        except Exception as e:
            print(f"{label}: FAILED {gid}: {e}")

    return resolved


async def get_common_group_ids(app, user_id):
    result = set()

    try:
        common_chats = await app.get_common_chats(user_id)

        for chat in common_chats:
            result.add(chat.id)

    except errors.FloodWait as e:
        print(f"FloodWait while checking {user_id}: sleep {e.value}s")
        await asyncio.sleep(e.value)

    except Exception as e:
        print(f"Cannot get common chats for user {user_id}: {e}")

    return result


async def main():
    rows = []

    total_a = 0
    total_b_0 = 0
    total_b_1 = 0
    total_b_gt_1 = 0

    async with Client(
        SESSION_NAME,
        api_id=API_ID,
        api_hash=API_HASH,
        sleep_threshold=60
    ) as app:

        target = await app.get_chat(TARGET_GROUP)
        print(f"\nTarget group: {target.title} {target.id}\n")

        check_a = await resolve_group_ids(app, CHECK_GROUPS_A, "A")
        check_b = await resolve_group_ids(app, CHECK_GROUPS_B, "B")

        print("\nStart checking users...\n")

        checked = 0

        async for member in app.get_chat_members(target.id):
            if USER_LIMIT and checked >= USER_LIMIT:
                break

            user = member.user

            if not user:
                continue

            checked += 1

            common_ids = await get_common_group_ids(app, user.id)

            a_result = len(common_ids & check_a) > 0
            b_result = len(common_ids & check_b)

            if a_result:
                total_a += 1

            if b_result == 0:
                total_b_0 += 1
            elif b_result == 1:
                total_b_1 += 1
            else:
                total_b_gt_1 += 1

            username = f"@{user.username}" if user.username else ""

            rows.append([
                user.id,
                username,
                user.first_name or "",
                user.last_name or "",
                bool(user.is_bot),
                a_result,
                b_result,
                ", ".join(map(str, sorted(common_ids))),
            ])

            print(
                f"{checked}. {user.id} {username} | "
                f"A={a_result} | B={b_result}"
            )

    wb = Workbook()
    ws = wb.active
    ws.title = "results"

    ws.append([
        "user_id",
        "username",
        "first_name",
        "last_name",
        "is_bot",
        "a_result",
        "b_result",
        "common_group_ids",
    ])

    for row in rows:
        ws.append(row)

    summary = wb.create_sheet("summary")
    summary.append(["metric", "value"])
    summary.append(["checked_users", len(rows)])
    summary.append(["total_A_true", total_a])
    summary.append(["total_B_0", total_b_0])
    summary.append(["total_B_1", total_b_1])
    summary.append(["total_B_greater_than_1", total_b_gt_1])

    wb.save(OUTPUT_FILE)

    print("\nDONE")
    print(f"Checked users: {len(rows)}")
    print(f"Total of A: {total_a}")
    print(f"Total of B = 0: {total_b_0}")
    print(f"Total of B = 1: {total_b_1}")
    print(f"Total of B > 1: {total_b_gt_1}")
    print(f"Saved XLSX: {OUTPUT_FILE}")


if __name__ == "__main__":
    asyncio.run(main())