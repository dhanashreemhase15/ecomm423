from django.shortcuts import render,HttpResponse,redirect
from django.views import View 
from django.contrib.auth.models import User
from django.contrib.auth import authenticate,login,logout
from .models import Product,Cart, Order
from django.db.models import Q
import random
import razorpay
from django.core.mail import send_mail

# Create your views here.
def about(request):
    return HttpResponse("This is about page")

def contact(request):
    return HttpResponse("This is contact page")

def edit(request,rid):  #id=45
    print("---------------Id to be edited:",rid)
    return HttpResponse("Id to be edited:"+ rid)

class SimpleView(View):
    def get(self,request):
        return HttpResponse("Hello from Class Based views!!")
    
def hello(request):
    context={}
    context['greet']='Good morning, we are learning django templates'
    context['a']=23
    context['b']=120
    context['l']=[10,20,30,40,50]
    context['products']=[{'id':1,'name':'Samsung','cat':'mobile','price':4000},
                
                {'id':3,'name':'jeans','cat':'clothes','price':400},
                {'id':4,'name':'woodland office','cat':'shoes','price':3400}]
    return render(request,'hello.html',context)

#------------------------------------------------------------------
def home(request):
    # userid=request.user.id
    # print("ID:",userid)
    # print("Result:",request.user.is_authenticated)
    context={}
    p=Product.objects.filter(is_active=True)  #5 objects
    # print(p)
    context['products']=p
    return render(request,'index.html',context)
    
def product_details(request,pid):   #2
    # print("product id: ",pid)
    p=Product.objects.filter(id=pid)   #id=2,  queryset[product object(2)]
    # print(p)
    context={}
    context['products']=p
    return render(request,'product_details.html',context)

def register(request):
    if request.method=='POST':
        uname=request.POST['uname']
        upass=request.POST['upass']
        ucpass=request.POST['ucpass']
        context={}
        if uname=="" or upass=="" or ucpass=="":
            context['errmsg']="Fields cannot be Empty"
        elif upass != ucpass:
            context['errmsg']="password and confirm password didn't match"  
        else:
            try:
                u=User.objects.create(password=upass, username=uname,email=uname)
                u.set_password(upass)
                u.save()
                context['success']="User Created successfully"
            except Exception:
                context['errmsg']="User with same Username already Exists !!"
        return render(request,'register.html',context)  
    else:
        return render(request,'register.html')
    
def user_login(request):
    if request.method=='POST':
        uname=request.POST['uname']
        upass=request.POST['upass']
        context={}
        if uname=="" or upass=="":
            context['errmsg']="Fields cannot be Empty !"
            return render(request,'login.html',context)
        else:
            u=authenticate(username=uname,password=upass)
            #print(u) # object => fourthuser@gmail.com
            if u is not None:
                login(request,u)
                return redirect('/')
            else:
                context['errmsg']="Invalid Username & Password !"
                return render(request,'login.html',context)
    else:
        return render(request,'login.html')

def user_logout(request):
    logout(request)
    return redirect('/')

def catfilter(request,cv):
    q1=Q(cat=cv)
    q2=Q(is_active=True)
    p=Product.objects.filter(q1 & q2)
    context={}
    context['products']=p
    return render(request,'index.html',context)

def sort(request,sv):
    if sv == '0':  #desc
        col='-price'
    else:
        col='price'
    p=Product.objects.filter(is_active=True).order_by(col)
    context={}
    context['products']=p
    return render(request,'index.html',context)

def range(request):
    min=request.GET['min']
    max=request.GET['max']
    #print(min)   #  >=1000
    #print(max)   # <=5000
    q1=Q(price__gte=min)
    q2=Q(price__lte=max)
    q3=Q(is_active=True)
    p=Product.objects.filter(q1 & q2 & q3)
    context={}
    context['products']=p
    return render(request,'index.html',context)

def addtocart(request,pid):
    if request.user.is_authenticated:
        userid=request.user.id
        u=User.objects.filter(id=userid) #queryset[4th obj]
        p=Product.objects.filter(id=pid) #queryset[2nd obj]
        #check product exist or not
        context={}
        context['products']=p
        q1=Q(uid=u[0])
        q2=Q(pid=p[0])
        c=Cart.objects.filter(q1 & q2) # [obj(6)] / []
        n=len(c) # 1 or 0
        if n==1:
            context['msg']="Product Already Exist in CART !"
        else:
            c=Cart.objects.create(uid=u[0],pid=p[0])
            c.save()
            context['success']="Product Added Successfully to Cart !"
        return render(request,'product_details.html',context)
    else:
        return redirect('/login')
    
def viewcart(request):
    c=Cart.objects.filter(uid=request.user.id) # 5
    # print(c)#[<Cart: Cart object (5)>, <Cart: Cart object (8)>]
    n=len(c)
    s=0
    for x in c:
        # print(x.pid.price)
        s= s + x.pid.price*x.qty
    # print(s)
    context={}
    context['total']=s
    context['n']=n
    context['products']=c   #3 objects
    return render(request,'cart.html',context)

def remove(request,cid):
    c=Cart.objects.filter(id=cid)
    # print(c)
    c.delete()
    return redirect('/viewcart')
    #return HttpResponse("Done")

def updateqty(request,qv,cid):
    c=Cart.objects.filter(id=cid) #[cart obj(5)]
    if qv == '1':
        t=c[0].qty+1
        c.update(qty=t)
    else:
        if c[0].qty>1:
            t=c[0].qty-1
            c.update(qty=t)
    return redirect('/viewcart')

def placeorder(request):
    userid=request.user.id
    c=Cart.objects.filter(uid=userid) #[3 obj]
    print(c)
    oid=random.randrange(1000,9999)
    print(oid)
    for x in c:
        #print(x.uid,"-",x.pid,"-",x.qty)
        o=Order.objects.create(order_id=oid,pid=x.pid,uid=x.uid,qty=x.qty)
        o.save()
        x.delete()
    orders=Order.objects.filter(uid=userid)
    n=len(orders)
    s=0
    for x in orders:
        # print(x.pid.price)
        s= s + x.pid.price*x.qty
    # print(s)
    context={}
    context['total']=s
    context['n']=n
    context['products']=orders  #3 objects
    # return HttpResponse('place order')
    return render(request,'placeorder.html',context)

def makepayment(request):
    orders=Order.objects.filter(uid=request.user.id)
    n=len(orders)
    s=0
    for x in orders:
        s= s + x.pid.price*x.qty
    print(s)
    client = razorpay.Client(auth=("rzp_test_SMLUwdGX9VDw7A", "wQR3aQElcIjnPzKUlTNBZ6KW"))
    data = { "amount": s*100, "currency": "INR", "receipt": "order_rcptid_11" }
    payment = client.order.create(data=data) #Amount is in currency subunits.
    # print(payment)
    context={}
    context['data']=payment
    return render(request,'pay.html',context)
    # return HttpResponse("In payment page")

def sendusermail(request):
    userid=request.user.id
    uemail=request.user.email
    print(userid)
    print(uemail)
    msg="Order Details are: "
    send_mail(
        "Ekart-Order Placed Successfully - E423",
        msg,
        "dhanutdy15@gmail.com",
        [uemail],
        fail_silently=False,
    )
    return HttpResponse("Mail sent successfully !")