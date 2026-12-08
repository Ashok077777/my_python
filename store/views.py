
from django.shortcuts import render, redirect 
from django.views.decorators.http import require_POST
import requests
from .models import Order, OrderItem
from django.contrib.auth.models import User
from django.contrib.auth import authenticate,login,logout

import requests
from django.shortcuts import render
from django.contrib.auth.decorators import login_required

from django.views.decorators.cache import never_cache


@never_cache
@login_required(login_url='login')
def home(request):
    products = []
    error = None

    try:
        response = requests.get(
            "https://dummyjson.com/products?limit=500",
            timeout=15
        )

        response.raise_for_status()

        data = response.json()
        products = data.get("products", [])

    except requests.RequestException as e:
        print("API Error:", e)
        error = "Products are temporarily unavailable."

    return render(request, "store/home.html", {
        "products": products,
        "error": error
    })


def product_details(request, product_id):
    try:
        response = requests.get(
            f"https://dummyjson.com/products/{product_id}",
            timeout=15
        )
        response.raise_for_status()

        product = response.json()

    except requests.RequestException:
        return render(request, 'store/detail.html', {
            'error': 'Unable to load product'
        })

    return render(request, 'store/detail.html', {
        'product': product
    })



@require_POST
def add_to_cart(request, product_id):

    cart = request.session.get('cart', {})

    product_id = str(product_id)

    cart[product_id] = cart.get(product_id, 0) + 1

    request.session['cart'] = cart

    return redirect('cart')



def cart(request):

    cart_data = request.session.get('cart', {})

    products = []
    grand_total = 0

    for product_id, quantity in cart_data.items():

        try:
            response = requests.get(
                 f"https://dummyjson.com/products/{product_id}",
                            timeout=15
            )
            response.raise_for_status()

            product = response.json()

            product['quantity'] = quantity

            product['total_price'] = (
                product['price'] * quantity
            )

            grand_total += product['total_price']

            products.append(product)

        except requests.RequestException:
            continue

    return render(request, 'store/cart.html', {
        'products': products,
        'grand_total': round(grand_total, 2)
    })



@require_POST
def price_adj(request, id, action):

    cart_data = request.session.get('cart', {})

    product_id = str(id)

    if product_id in cart_data:

        if action == 'increase':
            cart_data[product_id] += 1

        elif action == 'decrease':
            cart_data[product_id] -= 1

            if cart_data[product_id] <= 0:
                del cart_data[product_id]

    request.session['cart'] = cart_data

    return redirect('cart')



   
@require_POST
def place_order(request):

    
    customer_name = request.POST.get('customer_name')
    phone = request.POST.get('phone')
    address = request.POST.get('address')   

    
    cart_data = request.session.get('cart', {})

    if not cart_data:
        return redirect('cart')

    
    products = []
    grand_total = 0

    for product_id, quantity in cart_data.items():

        try:
            response = requests.get(
                f"https://dummyjson.com/products/{product_id}",
                           timeout=15
            )
            response.raise_for_status()

            product = response.json()

            price = float(product['price'])
            subtotal = price * quantity

            product['quantity'] = quantity
            product['subtotal'] = subtotal

            grand_total += subtotal
            products.append(product)

        except (requests.RequestException, ValueError, KeyError):
            return redirect('cart')

    
    order = Order.objects.create(
        customer_name=customer_name,
        phone=phone,
        address=address,
        total_amount=round(grand_total, 2)
    )


    for product in products:

        OrderItem.objects.create(
            order=order,
            product_id=product['id'],
            product_name=product['title'],
            price=product['price'],
            quantity=product['quantity'],
            subtotal=round(product['subtotal'], 2)
        )


    request.session['cart'] = {}


    return render(request, 'store/success.html', {
        'order': order
    })




def checkout(request):

    cart_data = request.session.get('cart', {})

    if not cart_data:
        return redirect('cart')

    return render(request, 'store/order.html')


def user_login(request):
    
    if request.method=='POST':
        
        username=request.POST['username']
        password=request.POST['password']
        
        user=authenticate(request,username=username,password=password)
        
        if user is not None:
            
            login(request ,user)
            
            return redirect('home')
        
        else:
            error_message="username or password wrong"
            return render(request , 'store/login.html', {"error_message":error_message})

    return render(request , 'store/login.html')
    

def user_register(request):
    
    if request.method=='POST':
        
        username=request.POST['name']
        email=request.POST['email']
        phone=request.POST['phone']
        password=request.POST['password']
        confirm_password=request.POST['confirm_password']
        
        
        if password== confirm_password:
            
            if User.objects.filter(username=username).exists():
                
                return render(request,  'store/register.html',{"error_message":"username aldery created"})
            
            
            try:
                
            
                       
        
            
        
                user=User.objects.create_user(username,email,password,)
                user.save()
                login(request ,user)
                
                return redirect('user_login/')
            
            except:
                
                error_message="somthing wrong try again"
                return render( request,  'store/register.html',{"error_message":error_message})
                
                
                
            
                
                
                
                
            
           
                


        else:
            error_message="worng confirm password"
            return render( request,  'store/register.html',{"error_message":error_message})
            
            
     
    return render (request , 'store/register.html')

def user_logout(request):
    logout(request)
    return redirect('login')
