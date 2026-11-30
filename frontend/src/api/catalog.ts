import { api } from "./client";
import type { Brand, Car, Category, Feature, Paginated } from "./types";

export interface CarFilters {
  page?: number;
  page_size?: number;
  search?: string;
  brand?: number;
  category?: number;
  fuel_type?: string;
  transmission?: string;
  condition?: string;
  status?: Car["status"];
  min_price?: string;
  max_price?: string;
  min_year?: string;
  max_year?: string;
  ordering?: string;
  is_featured?: boolean;
}

export async function getCars(
  filters: CarFilters = {},
): Promise<Paginated<Car>> {
  const response = await api.get<Paginated<Car>>("/cars/", { params: filters });
  return response.data;
}

export async function getCar(slug: string): Promise<Car> {
  const response = await api.get<Car>(`/cars/${encodeURIComponent(slug)}/`);
  return response.data;
}

export async function getBrands(): Promise<Paginated<Brand>> {
  const response = await api.get<Paginated<Brand>>("/brands/");
  return response.data;
}

export async function getCategories(): Promise<Paginated<Category>> {
  const response = await api.get<Paginated<Category>>("/categories/");
  return response.data;
}

export async function getFeatures(): Promise<Paginated<Feature>> {
  const response = await api.get<Paginated<Feature>>("/features/");
  return response.data;
}
