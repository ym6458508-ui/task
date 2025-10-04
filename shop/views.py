from django.shortcuts import render , redirect
from .models import Product , Order
from django.views.generic import ListView , DetailView , DeleteView , CreateView , UpdateView
from django.urls import reverse_lazy
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db import transaction
from django.contrib import messages
from django.shortcuts import get_object_or_404


class ProductListView(ListView):
    model = Product
    template_name = 'shop/product_list.html'
    context_object_name = 'products'

class ProductDetailView(DetailView):
    model = Product
    template_name = 'shop/product_detail.html'
    context_object_name = 'product'

class ProductCreateView(LoginRequiredMixin, CreateView):
    model = Product
    template_name = 'shop/product_form.html'
    fields = ['name', 'description', 'price', 'stock']
    success_url = reverse_lazy('product_list')


class ProductUpdateView(LoginRequiredMixin, UpdateView):
    model = Product
    template_name = 'shop/product_form.html'
    fields = ['name', 'description', 'price', 'stock']
    success_url = reverse_lazy('product_list')


class ProductDeleteView(LoginRequiredMixin, DeleteView):
    model = Product
    template_name = 'shop/product_confirm_delete.html'
    success_url = reverse_lazy('product_list')

class OrderListView(LoginRequiredMixin, ListView):
    model = Order
    template_name = 'shop/order_list.html'
    context_object_name = 'orders'

class OrderDetailView(LoginRequiredMixin, DetailView):
    model = Order
    template_name = 'shop/order_detail.html'
    context_object_name = 'order'

class OrderCreateView(LoginRequiredMixin, CreateView):
    model = Order
    template_name = 'shop/order_form.html'
    fields = ['quantity']
    success_url = reverse_lazy('order_list')

    def dispatch(self, request, *args, **kwargs):
        self.product = get_object_or_404(Product, pk=self.kwargs['product_id'])
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['product'] = self.product
        return context

    def form_valid(self, form):
        quantity = form.cleaned_data['quantity']
        
        if self.product.stock < quantity:
            messages.error(self.request, f'Not enough stock! Only {self.product.stock} available.')
            return self.form_invalid(form)
        
        with transaction.atomic():
            form.instance.user = self.request.user
            form.instance.product = self.product
            self.product.stock -= quantity
            self.product.save()
            messages.success(self.request, 'Order placed successfully!')
            return super().form_valid(form)

class OrderUpdateView(LoginRequiredMixin, UpdateView):
    model = Order
    template_name = 'shop/order_form.html'
    fields = ['quantity']
    success_url = reverse_lazy('order_list')

    def get_queryset(self):
        return Order.objects.filter(user=self.request.user)

    def form_valid(self, form):
        order = self.get_object()
        old_quantity = order.quantity
        new_quantity = form.cleaned_data['quantity']
        quantity_diff = new_quantity - old_quantity

        if quantity_diff > order.product.stock:
            messages.error(
                self.request,
                f'Not enough stock! Only {order.product.stock} additional items available.'
            )
            return self.form_invalid(form)

        with transaction.atomic():
            order.product.stock -= quantity_diff
            order.product.save()
            messages.success(self.request, 'Order updated successfully!')
            return super().form_valid(form)


class OrderDeleteView(LoginRequiredMixin, DeleteView):
    model = Order
    template_name = 'shop/order_confirm_delete.html'
    success_url = reverse_lazy('order_list')

    def get_queryset(self):
        return Order.objects.filter(user=self.request.user)

    def delete(self, request, *args, **kwargs):
        order = self.get_object()
        
        with transaction.atomic():
            order.product.stock += order.quantity
            order.product.save()
            messages.success(request, 'Order cancelled and stock restored!')
            return super().delete(request, *args, **kwargs)