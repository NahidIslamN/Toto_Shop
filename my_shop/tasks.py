
from celery import shared_task
from django.core.exceptions import ObjectDoesNotExist
import stripe

from django.core.files.storage import default_storage
from .models import Product
from django.conf import settings

# Set Stripe secret key
stripe.api_key = 'sk_test_51RPSNiRqXCDX3CQX2hPdkFz3ei40SaviEDe3xV9Xv3pYy0tXdkOw3WB4feDdxvWWMrnVi0eVWvsUc32LEYRzLWSL00h6zXgKVu'

@shared_task
def create_stripe_product_and_upload_image(product_id, image_path):
    try:
        # Fetch the product instance
        product = Product.objects.get(id=product_id)
       

        # Upload image to your file storage (just a placeholder, modify as needed)
        if image_path:
            # Simulating image upload task to external storage (e.g., S3, Cloudinary, etc.)
            uploaded_image = default_storage.save(image_path, product.image)
            product.image = uploaded_image

        # Create a Stripe product
        stripe_product = stripe.Product.create(
            name=product.product_name,
            description=product.description,
        )
        product.stripe_product_id = stripe_product.id

        # Create a Stripe price for the product
        stripe_price = stripe.Price.create(
            unit_amount=int(product.price * 100),  # Amount in cents
            currency='usd',  # Modify the currency as needed
            product=stripe_product.id,
        )

        # Save the Stripe price_id to your product instance
  
        product.stripe_price_id = stripe_price.id
        product.save()
      
        return f'{product.stripe_price_id} {product.stripe_product_id}'
    
    except Exception as e:
        return f"Error creating Stripe product: {str(e)}"



@shared_task
def update_stripe_product_and_price(product_id, image_path=None):
    try:
        # Fetch the product instance
        product = Product.objects.get(id=product_id)

        # Update image if it's provided
        if image_path:
            # Simulate image upload task to external storage (e.g., S3, Cloudinary, etc.)
            uploaded_image = default_storage.save(image_path, product.image)
            product.image = uploaded_image
            product.save()

        # Fetch the Stripe product and price ID
        stripe_product_id = product.stripe_product_id
        stripe_price_id = product.stripe_price_id


        # If no Stripe product or price ID, return error
        if not stripe_product_id or not stripe_price_id:
            return f"Product {product_id} does not have an associated Stripe product or price ID."

        # Create a new price with the updated unit amount (the new price in cents)
        new_price = stripe.Price.create(
            unit_amount=int(product.price * 100),  # New price in cents
            currency='usd',  # Change the currency as needed
            product=stripe_product_id,
        )

        # Update the product's default_price to the new price
        stripe.Product.modify(
            stripe_product_id,
            default_price=new_price.id  # Set the new price as the default price
        )

        stripe.Price.modify(
            stripe_price_id,
            active=False  # Deactivates the price
        )




        # Update the product in your database with the new stripe_price_id
        product.stripe_price_id = new_price.id  # Save the new price ID to the product
        product.save()

        return f"Product {product.product_name} updated with new price: {product.price} and image"

    except Exception as e:
        return f"Error updating Stripe product and price for Product {product_id}: {str(e)}"



# @shared_task
# def delete_stripe_product_and_price(product_id):        
#     try:
#         # Fetch the product instance from the database
#         product = Product.objects.get(id=product_id)
#         # Check if the product has an associated Stripe product ID
#         stripe_product_id = product.stripe_product_id


#         stripe.Product.delete(stripe_product_id)
        
        
#     except ObjectDoesNotExist:
#         return f"Error: Product with ID {product_id} not found in the database."
#     except Exception as e:
#         return f"Error deleting Stripe product and price for Product {product_id}: {str(e)}"