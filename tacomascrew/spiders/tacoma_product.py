import json
import scrapy


class TacomaProductSpider(scrapy.Spider):
    name = "tacoma_product"
    allowed_domains = ["tacomascrew.com"]

    headers = {
        "accept": "application/json, text/plain, */*",
        "accept-language": "en-US,en;q=0.9",
        "cache-control": "no-cache",
        "content-type": "application/json;charset=UTF-8",
        "origin": "https://www.tacomascrew.com",
        "pragma": "no-cache",
        "referer": "https://www.tacomascrew.com/Catalog/bearings/ball-bearings/605-506",
        "sec-ch-ua": '"Chromium";v="148", "Google Chrome";v="148", "Not/A)Brand";v="99"',
        "sec-ch-ua-mobile": "?0",
        "sec-ch-ua-platform": '"Windows"',
        "sec-fetch-dest": "empty",
        "sec-fetch-mode": "cors",
        "sec-fetch-site": "same-origin",
        "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/148.0.0.0 Safari/537.36",
        "x-requested-with": "XMLHttpRequest",
    }

    cookies = {
        "CurrentLanguageId": "a26095ef-c714-e311-ba31-d43d7e4e88b2",
        "SetContextLanguageCode": "en-us",
        "CurrentCurrencyId": "30b432b9-a104-e511-96f5-ac9e17867f77",
        "XCONNECT_VISITOR_ID": "9445259c-b5ef-4697-85e9-6afb8bc41f23",
        "InsiteCacheId": "27d23dba-c9a1-4e01-8436-1a8c928783d3",
        "CurrentFulfillmentMethod": "Ship",
        "CurrentPickUpWarehouseId": "77e8c4e8-309f-4dbc-9532-ab9800d1fa32",
    }

    def start_requests(self):
        product_id = "fc6b9aea-b838-4f62-8bf4-ab9101527040"
        data_api_url = f"https://www.tacomascrew.com/api/v1/products/{product_id}?addToRecentlyViewed=true&applyPersonalization=true&categoryId=d0f6aa4b-8369-45b1-ba85-abfa01121dbb&expand=documents,specifications,styledproducts,htmlcontent,attributes,crosssells,pricing,relatedproducts,brand&getLastPurchase=true&includeAlternateInventory=true&includeAttributes=IncludeOnProduct,NotFromCategory&replaceProducts=false"

        yield scrapy.Request(
            url=data_api_url,
            headers=self.headers,
            cookies=self.cookies,
            callback=self.parse_product_data,
        )

    def parse_product_data(self, response):
        data = json.loads(response.text)
        product = data.get("product", {})
        uom = product.get("unitOfMeasureDescription", "PKG")

        scraped_item = {
            "product_name": product.get("shortDescription"),
            "product_id": f"Part #: {product.get('sku')}",
            "shipping_weight": product.get("shippingWeight"),   
            "description": product.get("htmlContent", "")
            .replace("•", "")
            .strip(),
            "price": None,  
            "item_specs": {},
        }

        # realTimePricingResults[0].actualPrice

        product = data.get("realTimePricingResults").get("actualPrice")

        attributes = product.get("attributeTypes", [])
        for attr in attributes:
            label = attr.get("label")
            values = attr.get("attributeValues", [])
            if label and values:
                scraped_item["item_specs"][label] = values[0].get("valueDisplay")

        pricing_url = "https://www.tacomascrew.com/api/v1/realtimepricing"
        pricing_payload = {
            "productPriceParameters": [
                {
                    "productId": "fc6b9aea-b838-4f62-8bf4-ab9101527040",
                    "unitOfMeasure": "EA",
                    "qtyOrdered": 1,
                }
            ]
        }

        yield scrapy.Request(
            url=pricing_url,
            method="POST",
            headers=self.headers,
            cookies=self.cookies,
            body=json.dumps(pricing_payload),
            callback=self.parse_pricing_data,
            meta={"item": scraped_item, "uom": uom},
        )

    def parse_pricing_data(self, response):
        scraped_item = response.meta["item"]
        uom = response.meta["uom"]
        data = json.loads(response.text)

        pricing_results = data.get("realTimePricingResults", [])
        if pricing_results:
            actual_price = pricing_results[0].get("actualPrice")
            
            scraped_item["price"] = actual_price  
        else:
            scraped_item["price"] = 0.0

        inventory_url = "https://www.tacomascrew.com/api/v1/realtimeinventory"
        inventory_payload = {
            "productIds": [
                "fc6b9aea-b838-4f62-8bf4-ab9101527040",
            ]
        }

        yield scrapy.Request(
            url=inventory_url,
            method="POST",
            headers=self.headers,
            cookies=self.cookies,
            body=json.dumps(inventory_payload),
            callback=self.parse_inventory_data,
            meta={"item": scraped_item},
        )

    def parse_inventory_data(self, response):
        scraped_item = response.meta["item"]
        data = json.loads(response.text)

        results = data.get("realTimeInventoryResults", [])
        if results:
            inventory_dtos = results[0].get("inventoryAvailabilityDtos", [])
            if inventory_dtos:
                availability_msg = (
                    inventory_dtos[0].get("availability", {}).get("message")
                )
                scraped_item["instock"] = availability_msg
                if availability_msg == "In Stock":
                    scraped_item["stocktime"] = "Ships in 24 Hours"
                else:
                    scraped_item["stocktime"] = "Out of Stock"

        yield scraped_item