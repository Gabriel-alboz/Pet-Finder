"""Summarize administrative pet rows without displaying their contents."""
from scripts.inspect_batch_bc import client
from Pet_Finder.services.pets import _pet


def main():
    with client() as connection:
        response = connection.get("workspace/151970/table/918407/content", params={"per_page": 100, "page": 1})
        print("HTTP:", response.status_code)
        response.raise_for_status()
        body = response.json()
        valid = 0
        for row in body["items"]:
            try:
                _pet(row)
                valid += 1
            except Exception:
                pass
        print("Rows on first page:", len(body["items"]))
        print("Rows accepted by pet validator:", valid)
        print("More pages:", bool(body.get("nextPage")))


if __name__ == "__main__":
    main()
