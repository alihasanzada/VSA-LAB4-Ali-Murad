# Laboratoriya işi №4 — Həş cədvəlləri

Qarabağ Universiteti · Verilənlərin strukturu və alqoritmlər – 1

Əli Həsənov və Murad Mahmudov · KOM25

## İşə salmaq

Python 3.10 və ya daha yeni versiya kifayətdir. Əlavə paketlər tələb olunmur.

```bash
python -m unittest -v
python benchmark.py
```

[Təcrübənin nəticələri və texniki hesabat (PDF)](VSA1_Labwork_4_Hesabat.pdf)

## Kitab kataloqu və firewall siyahısı

`SeparateChainingHash` kitabları ISBN üzrə zəncirlərdə saxlayır. Horner qaydası ilə alınmış həş koduna sadə qalıq və ya MAD sıxışdırması tətbiq edilir. Cədvəl λ ≥ 1 olduqda 2N-dən böyük ilk sadə ölçüyə keçir. Uğurlu silmədən sonra λ < 0,25 olduqda N/2-yə ən yaxın sadə ölçüyə keçir. Minimum tutum 3-dür.

`OpenAddressingHash` IP açarlarını bir massivdə saxlayır. Xətti və kvadratik yoxlama, həmçinin `ACTIVE`, `EMPTY` və `DELETED` vəziyyətləri dəstəklənir. `DELETED` xanalar axtarışı davam etdirməyə və sonrakı əlavələrdə həmin yeri istifadə etməyə imkan verir. λ > 0,5 olduqda cədvəl 2N-dən böyük ilk sadə ölçüyə keçir və ancaq aktiv açarları köçürür.

```python
from hash_tables import Book, OpenAddressingHash, ProbeMode, SeparateChainingHash
from hashing import Compression

catalog = SeparateChainingHash(compression=Compression.MAD)
catalog.insert(Book("9780132847377", "Data Structures and Algorithm Analysis in C++", "Mark Allen Weiss"))
book = catalog.find_by_isbn("9780132847377")
catalog.remove("9780132847377")

blacklist = OpenAddressingHash(mode=ProbeMode.QUADRATIC)
blacklist.insert("192.0.2.10")
blocked, probes = blacklist.contains("192.0.2.10")
blacklist.remove("192.0.2.10")
```

`insert` təkrar açarda, `remove` isə tapılmayan açarda `False` qaytarır. Açıq ünvanlamada sabit tutum rejimi qoşularsa, yoxlama ardıcıllığında boş və ya silinmiş xana tapılmadıqda `insert` yenə `False` qaytarır.

## Ölçmə qaydası

- `benchmark.py` seed 42 ilə sintetik, unikal ISBN-13 açarları yaradır. İlk 5 000 açarla `a = 1` və `a = 37` müqayisə edilir. Əvvəldən istifadə olunmuş başlanğıc indeksinə düşən hər yeni açar bir kolliziya sayılır.
- Üç toqquşma həlli eyni ISBN ardıcıllığı, `a = 37`, sadə qalıq və sabit `N = 10007` ilə ölçülür. Avtomatik ölçü dəyişikliyi yalnız təcrübə rejimində söndürülür.
- Zəncirləmədə addım ISBN müqayisəsidir. Açıq ünvanlamada addım baxılan xanadır. Maksimum ölçü zəncirdəki kitabların və ya yanaşı dolu xanaların ən uzun ardıcıllığıdır. Klaster massiv kənarından keçərsə, bir klaster kimi sayılır.
- 0,25, 0,50, 0,75 və 0,90 hədəfləri üçün element sayı ən yaxın tam ədədə yuvarlaqlaşdırılır. Nəticələrdə reallaşan yük və uğursuz əlavə sayı ayrıca göstərilir. Tapılmayan sorğular üçün cədvəldə olmayan eyni 5 000 açar istifadə edilir.

Axtarış ölçmələrini cədvəl proqramında təhlil etmək üçün CSV faylı yaradın.

```bash
python benchmark.py --csv results.csv
```

`target_keys` planlaşdırılan, `inserted` isə uğurla əlavə olunan açarların sayıdır.
`average_hit_probes` və `average_miss_probes` tapılan və tapılmayan açarlar üçün orta
addım sayını göstərir. Kolliziya müqayisəsi terminalda çap olunur.
