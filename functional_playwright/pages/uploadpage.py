import re
from collections.abc import Sequence
from pathlib import Path

from playwright.sync_api import Page, expect

from functional_playwright.pages.data_peek import assert_data_peek_matches_file


class UploadPage:
    def __init__(self, page: Page) -> None:
        self.page = page
        self.load_data_link = page.get_by_role(
            "link", name="You can load your own data"
        )
        self.browse_files_button = page.get_by_role(
            "button", name=re.compile(r"^(?:Browse Files|Choose local file)$")
        )
        self.start_upload_button = page.locator(
            '[data-test-id="upload-method-inline-start"]:enabled, #btn-start:enabled'
        )
        self.close_upload_button = page.get_by_role(
            "button", name="Close", exact=True
        )

    def upload_file(self, file_path: Path) -> None:
        self.upload_files([file_path])

    def upload_files(self, file_paths: Sequence[Path]) -> None:
        if not file_paths:
            raise ValueError("Provide at least one file to upload.")

        self.load_data_link.click()
        with self.page.expect_file_chooser() as file_chooser_info:
            self.browse_files_button.click()
        file_chooser_info.value.set_files([str(file_path) for file_path in file_paths])
        self.start_upload_button.click()

        if self.close_upload_button.is_visible():
            upload_rows = self.page.locator(".upload-row")
            expect(upload_rows).to_have_count(len(file_paths))
            for index, file_path in enumerate(file_paths):
                upload_row = upload_rows.nth(index)
                expect(upload_row.locator(".upload-title")).to_have_value(
                    file_path.name
                )
                expect(
                    upload_row.locator(".upload-percentage")
                ).to_have_text("100%")
            self.close_upload_button.click()

        dataset_items = [
            self.page.locator(".content-item").filter(has_text=file_path.name)
            for file_path in file_paths
        ]
        for dataset_item in dataset_items:
            expect(dataset_item).to_have_attribute("data-state", "ok")
            expect(dataset_item).to_have_class(re.compile(r"\balert-success\b"))

        for dataset_item, file_path in zip(dataset_items, file_paths):
            dataset_item.click()
            data_peek = dataset_item.locator(".dataset-peek")
            expect(data_peek).to_be_visible()

            assert_data_peek_matches_file(data_peek, file_path)
