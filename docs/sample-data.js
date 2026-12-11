/* Generated from ../data/example-prices.json and ../data/example-basket.json
   by tests/generate_expected.py. Do not edit by hand. */
'use strict';
const SAMPLE_BOOK = [
 {
  "item": "أرز",
  "shop": "كارفور",
  "unit": "kg",
  "price": "42.00",
  "noted_on": "2026-12-10",
  "note": "سعر توضيحي"
 },
 {
  "item": "أرز",
  "shop": "بقالة الحاج سيد",
  "unit": "kg",
  "price": "39.50",
  "noted_on": "2026-12-10",
  "note": "سعر توضيحي"
 },
 {
  "item": "أرز",
  "shop": "سوق الخضار",
  "unit": "kg",
  "price": "37.00",
  "noted_on": "2026-12-10",
  "note": "سعر توضيحي"
 },
 {
  "item": "سكر",
  "shop": "كارفور",
  "unit": "kg",
  "price": "35.00",
  "noted_on": "2026-12-10",
  "note": "سعر توضيحي"
 },
 {
  "item": "سكر",
  "shop": "بقالة الحاج سيد",
  "unit": "kg",
  "price": "34.00",
  "noted_on": "2026-12-10",
  "note": "سعر توضيحي"
 },
 {
  "item": "سكر",
  "shop": "سوق الخضار",
  "unit": "kg",
  "price": "38.00",
  "noted_on": "2026-12-10",
  "note": "سعر توضيحي"
 },
 {
  "item": "زيت",
  "shop": "كارفور",
  "unit": "L",
  "price": "98.00",
  "noted_on": "2026-12-10",
  "note": "سعر توضيحي"
 },
 {
  "item": "زيت",
  "shop": "بقالة الحاج سيد",
  "unit": "L",
  "price": "105.00",
  "noted_on": "2026-12-10",
  "note": "سعر توضيحي"
 },
 {
  "item": "زيت",
  "shop": "سوق الخضار",
  "unit": "L",
  "price": "110.00",
  "noted_on": "2026-12-10",
  "note": "سعر توضيحي"
 },
 {
  "item": "عدس",
  "shop": "كارفور",
  "unit": "kg",
  "price": "60.00",
  "noted_on": "2026-12-10",
  "note": "سعر توضيحي"
 },
 {
  "item": "عدس",
  "shop": "بقالة الحاج سيد",
  "unit": "kg",
  "price": "55.00",
  "noted_on": "2026-12-10",
  "note": "سعر توضيحي"
 },
 {
  "item": "عدس",
  "shop": "سوق الخضار",
  "unit": "kg",
  "price": "52.00",
  "noted_on": "2026-12-10",
  "note": "سعر توضيحي"
 },
 {
  "item": "شاي",
  "shop": "كارفور",
  "unit": "pack",
  "price": "62.00",
  "noted_on": "2026-12-10",
  "note": "سعر توضيحي"
 },
 {
  "item": "شاي",
  "shop": "بقالة الحاج سيد",
  "unit": "pack",
  "price": "65.00",
  "noted_on": "2026-12-10",
  "note": "سعر توضيحي"
 },
 {
  "item": "لبن",
  "shop": "كارفور",
  "unit": "L",
  "price": "36.00",
  "noted_on": "2026-12-10",
  "note": "سعر توضيحي"
 },
 {
  "item": "لبن",
  "shop": "بقالة الحاج سيد",
  "unit": "L",
  "price": "33.00",
  "noted_on": "2026-12-10",
  "note": "سعر توضيحي"
 },
 {
  "item": "لبن",
  "shop": "سوق الخضار",
  "unit": "L",
  "price": "31.00",
  "noted_on": "2026-12-10",
  "note": "سعر توضيحي"
 }
];
const SAMPLE_BASKET = [
 {
  "item": "أرز",
  "quantity": "2",
  "unit": "kg"
 },
 {
  "item": "سكر",
  "quantity": "1",
  "unit": "kg"
 },
 {
  "item": "زيت",
  "quantity": "1",
  "unit": "L"
 },
 {
  "item": "عدس",
  "quantity": "0.5",
  "unit": "kg"
 },
 {
  "item": "شاي",
  "quantity": "1",
  "unit": "pack"
 },
 {
  "item": "لبن",
  "quantity": "1",
  "unit": "L"
 }
];

if (typeof module !== 'undefined' && module.exports) {
  module.exports = { SAMPLE_BOOK, SAMPLE_BASKET };
}
