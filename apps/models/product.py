from tortoise import fields, models

class Product(models.Model):
    id = fields.IntField(pk=True)
    name = fields.CharField(max_length=100)
    base_price = fields.DecimalField(max_digits=10, decimal_places=2, description="基础零售价")
    cv_value = fields.DecimalField(max_digits=10, decimal_places=2, description="产生的CV点数")

