# Define your item pipelines here
#
# Don't forget to add your pipeline to the ITEM_PIPELINES setting
# See: https://docs.scrapy.org/en/latest/topics/item-pipeline.html


# useful for handling different item types with a single interface
import json
import mysql.connector


class TacomascrewPipeline:

    def __init__(self):
        self.conn = mysql.connector.connect(
            host="localhost", user="root", password="actowiz", database="mwcomponents_11"
        )
        self.cur = self.conn.cursor()
        self.create_table()

    def create_table(self):
        self.cur.execute(
            """
            CREATE TABLE IF NOT EXISTS products (
                id INT AUTO_INCREMENT PRIMARY KEY,
                product_name VARCHAR(255),
                product_id VARCHAR(100),
                price VARCHAR(50),
                instock VARCHAR(50),
                stocktime VARCHAR(100),
                shipping_weight VARCHAR(50),
                description TEXT,
                item_specs TEXT
            )
        """
        )
        self.conn.commit()

    def process_item(self, item, spider):
        item_specs_json = json.dumps(item.get("item_specs", {}))

        sql = """
            INSERT INTO products (product_name, product_id, price, instock, stocktime, shipping_weight, description, item_specs)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """

        values = (
            item.get("product_name"),
            item.get("product_id"),
            str(item.get("price")),  
            item.get("instock"),
            item.get("stocktime"),
            item.get("shipping_weight"),
            item.get("description"),
            item_specs_json,
        )

        try:
            self.cur.execute(sql, values)
            self.conn.commit()
            spider.log(f"Data saved to DB for product: {item.get('product_id')}")
        except Exception as e:
            spider.log(f"Error saving to DB: {e}")

        return item

    def close_spider(self, spider):
        self.cur.close()
        self.conn.close()