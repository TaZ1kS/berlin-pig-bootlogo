# Berlin Pig Boot Logo

Оформлення завантажувача Motorola Edge 20 (`berlin`, XT2143-1). На тестовому телефоні працюють заставка зі свинею, кнопки меню fastboot, стрілки та іконка Android. Orange State відображається текстом. Екрани заряджання включені в образ, їхній вигляд на телефоні ще не перевірено.

![Заставка](assets/modified/logo_boot.png)

## Готові образи

Завантажте `logo_a.img` і `logo_b.img` зі [сторінки релізу](https://github.com/TaZ1kS/berlin-pig-bootlogo/releases/tag/v1.0.0). Кожен файл має розмір 32 МіБ. Вони побайтово однакові.

На Motorola Edge 20 з розблокованим завантажувачем перейдіть у bootloader fastboot. З каталогу із завантаженими файлами виконайте:

```sh
fastboot flash logo_a logo_a.img && fastboot flash logo_b logo_b.img && fastboot reboot
```

## Збірка

Відредаговані PNG лежать в `assets/modified/`, оригінальні в `assets/original/`. У `stock/logo.bin.gz` міститься стиснений оригінал обох однакових слотів. Скрипт використовує стокову таблицю ресурсів і кодує змінені зображення у MotoRun окремо для кожного рядка. Наприкінці він декодує всі 28 ресурсів і перевіряє пікселі за PNG.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python build.py
sha256sum build/logo_{a,b}.img
```

Очікуваний SHA-256 основної збірки для кожного слота:

```text
55f716b2302539666d73b7192643dbaf29e58f2388a627e0c15b8bc6f5feed1b
```

Для відтворення експериментів з Orange State запустіть `.venv/bin/python experiments.py`. У `build/` з’являться варіант із пікселізованою ілюстрацією, тест із розміщенням ресурсів як у стоку та контрольний стоковий образ зі зміною одного біта.

Для відновлення оригінального образу з репозиторію:

```sh
gzip -dc stock/logo.bin.gz > stock-logo.bin
fastboot flash logo_a stock-logo.bin && fastboot flash logo_b stock-logo.bin && fastboot reboot
```
