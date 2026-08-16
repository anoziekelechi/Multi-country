from sqlmodel import SQLModel, Field, String
from typing import Optional
from sqlalchemy import Column, Enum

class Country(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(sa_column=Column(String(50), unique=True, index=True))
    flag: str = Field(sa_column=Column(String(100)))  # e.g., URL to flag image
    currency: str = Field(sa_column=Column(String(10)))  # e.g., "NGN", "GHS", "LRD"



from sqlmodel import SQLModel, Field, Relationship
from typing import Optional
from .country import Country  # Import for FK

class Product(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(index=True)
    price: float = Field(gt=0)  # Ensure positive price
    country_id: int = Field(foreign_key="country.id")  # FK to Country
    country: Optional[Country] = Relationship(back_populates=None)  # Optional relationship for queries



from fastapi import APIRouter, Depends, HTTPException, Request
from sqlmodel import Session, select
from .database import get_session
from .models import Country, Product

router = APIRouter()

@router.get("/countries")
def get_countries(session: Session = Depends(get_session)):
    countries = session.exec(select(Country)).all()
    return [{"id": c.id, "name": c.name, "flag": c.flag, "currency": c.currency} for c in countries]

@router.get("/products")
def get_products(request: Request, session: Session = Depends(get_session)):
    subdomain = request.url.hostname.split('.')[0]  # e.g., "nig"
    country_name = SUBDOMAIN_MAP.get(subdomain)
    if not country_name:
        raise HTTPException(status_code=400, detail="Invalid subdomain")
    statement = select(Product).join(Country).where(Country.name == country_name)
    products = session.exec(statement).all()
    return [{"id": p.id, "name": p.name, "price": p.price, "currency": p.country.currency} for p in products]


SUBDOMAIN_MAP = {
    "nig": "Nigeria",
    "gh": "Ghana",
    "lib": "Liberia",
}



Frontend (React — Country Selection & Redirect)



import { useEffect, useState } from "react";
import api from "@/api/client";  // Your Axios
import { useNavigate } from "react-router-dom";

interface Country {
  id: number;
  name: string;
  flag: string;
  currency: string;
}

export default function Home() {
  const [countries, setCountries] = useState<Country[]>([]);
  const [loading, setLoading] = useState(true);
  const navigate = useNavigate();

  useEffect(() => {
    api.get("/countries")
      .then((res) => setCountries(res.data))
      .catch((err) => console.error("Failed to load countries", err))
      .finally(() => setLoading(false));
  }, []);

  const handleSelect = (country: string) => {
    const subdomain = country.toLowerCase().substring(0, 3);  // e.g., "nig" for Nigeria
    window.location.href = `https://${subdomain}.myshop.com`;  // Redirect to subdomain
  };

  return (
    <div className="min-h-screen bg-gray-50 flex flex-col items-center justify-center p-8">
      <h1 className="text-4xl font-bold mb-8">Select Your Country</h1>
      {loading ? (
        <p>Loading countries...</p>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          {countries.map((c) => (
            <button
              key={c.id}
              onClick={() => handleSelect(c.name)}
              className="bg-white p-6 rounded-lg shadow-md hover:shadow-xl transition flex flex-col items-center"
            >
              <img src={c.flag} alt={`${c.name} flag`} className="w-16 h-10 mb-4" />
              <h2 className="text-2xl font-semibold">{c.name}</h2>
              <p className="text-gray-600">Currency: {c.currency}</p>
            </button>
          ))}
        </div>
      )}
    </div>
  );
}


     #latest one to use


                      # nginx/nginx.conf — FINAL, MULTI-DOMAIN + ROOT DEFAULT
server {
  listen 80;
  listen 443 ssl;  # For HTTPS

  # ROOT DOMAIN — COUNTRY SELECTION PAGE (Home.tsx)
  server_name myshop.com www.myshop.com;

  root /usr/share/nginx/html;
  index index.html;

  location / {
    try_files $uri /index.html;  # React Router magic
  }

  location /api/ {
    proxy_pass http://backend:8000/;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    proxy_set_header X-Forwarded-Proto $scheme;
  }
}

# NIGERIA
server {
  listen 80;
  listen 443 ssl;
  server_name myshop.ng www.myshop.ng nig.myshop.com www.nig.myshop.com;

  root /usr/share/nginx/html;  # SAME BUILD
  index index.html;

  location / {
    try_files $uri /index.html;
  }

  location /api/ {
    proxy_pass http://backend:8000/;
    # same proxy headers
  }
}

# GHANA
server {
  listen 80;
  listen 443 ssl;
  server_name myshop.gh www.myshop.gh gh.myshop.com www.gh.myshop.com;

  root /usr/share/nginx/html;
  index index.html;

  location / {
    try_files $uri /index.html;
  }

  location /api/ {
    proxy_pass http://backend:8000/;
  }
}

# LIBERIA
server {
  listen 80;
  listen 443 ssl;
  server_name myshop.lr www.myshop.lr lib.myshop.com www.lib.myshop.com;

  root /usr/share/nginx/html;
  index index.html;

  location / {
    try_files $uri /index.html;
  }

  location /api/ {
    proxy_pass http://backend:8000/;
  }
}

# CATCH-ALL (Security — Block unknown domains)
server {
  listen 80 default_server;
  listen 443 ssl default_server;
  server_name _;
  return 444;  # Close connection — no response
}




# backend/api/main.py
from fastapi import Request

DOMAIN_MAP = {
    "myshop.ng": "Nigeria",
    "www.myshop.ng": "Nigeria",
    "myshop.gh": "Ghana",
    "www.myshop.gh": "Ghana",
    "myshop.lr": "Liberia",
    "www.myshop.lr": "Liberia",
}






@app.get("/products")
async def get_products(request: Request, session: Session = Depends(get_session)):
    host = request.headers.get("host", "")  # ← Gets domain from browser request
    country_name = DOMAIN_MAP.get(host)

    if not country_name:
        raise HTTPException(400, "Unsupported country/domain")

    # Filter products by country
    products = session.exec(select(Product).where(Product.country.has(name=country_name))).all()
    return products









