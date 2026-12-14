-- Тестовые данные для информационной системы «Зоомагазин»
-- Скрипт выполняется один раз при первичной инициализации базы.

INSERT INTO categories (name, description) VALUES
    ('Корма',          'Сухие и влажные корма для кошек, собак и других животных'),
    ('Лакомства',      'Лакомства и витаминные добавки для домашних животных'),
    ('Игрушки',        'Игрушки для кошек, собак и грызунов'),
    ('Аксессуары',     'Переноски, лежанки, ошейники, поилки и другие аксессуары'),
    ('Средства ухода', 'Шампуни, щётки, кондиционеры и средства гигиены'),
    ('Наполнители',    'Наполнители для кошачьих туалетов и клеток')
ON CONFLICT (name) DO NOTHING;

INSERT INTO suppliers (name, contact_person, phone, email, address) VALUES
    ('ООО «ЗооКорм»',    'Кириллов Андрей Петрович',  '+7 (8332) 45-12-30', 'sales@zookorm.ru',    'г. Киров, ул. Ленина, 15'),
    ('ООО «ПетПродукт»', 'Мельникова Ирина Сергеевна', '+7 (8332) 67-89-01', 'order@petproduct.ru', 'г. Киров, ул. Московская, 102'),
    ('ИП Иванов А. С.',  'Иванов Алексей Сергеевич',   '+7 (912) 345-67-89', 'ivanov@petopt.ru',    'г. Кирово-Чепецк, ул. Мира, 7'),
    ('ООО «АкваМир»',    'Сидорова Елена Викторовна',  '+7 (8332) 33-44-55', 'info@aquamir.ru',     'г. Киров, Октябрьский пр-т, 54'),
    ('ООО «Лапки Дома»', 'Петров Максим Олегович',     '+7 (8332) 12-34-56', 'shop@lapkidoma.ru',   'г. Киров, ул. Воровского, 43')
ON CONFLICT DO NOTHING;

-- Пароли хранятся только в виде bcrypt-хешей (cost = 12).
-- admin123 -> $2b$12$..., employee123 -> $2b$12$...
INSERT INTO users (full_name, login, password_hash, role) VALUES
    ('Сунцова Анна Дмитриевна', 'admin',
     '$2b$12$Arc3plqsbVZhSYTJGisxWew3t/R1D8I1Pzbf41S0U49NhKUcW5V46',
     'admin'),
    ('Смирнова Ольга Викторовна', 'employee',
     '$2b$12$shGNKsJlxLpQGB/us1ufG.5YQhSKxy38z6vCEWFJjTQguthtSzq2a',
     'employee')
ON CONFLICT (login) DO NOTHING;

INSERT INTO customers (full_name, phone, email) VALUES
    ('Иванов Пётр Сергеевич',     '+7 (912) 111-22-33', 'ivanov.petr@mail.ru'),
    ('Смирнова Ольга Викторовна', '+7 (912) 222-33-44', 'smirnova.olga@mail.ru'),
    ('Кузнецов Дмитрий Андреевич', '+7 (912) 333-44-55', 'kuznetsov.d@mail.ru'),
    ('Соколова Мария Игоревна',   '+7 (912) 444-55-66', 'sokolova.m@mail.ru'),
    ('Морозов Артём Владимирович', '+7 (912) 555-66-77', 'morozov.a@mail.ru');

INSERT INTO products (name, category_id, supplier_id, price, stock, description) VALUES
    ('Корм Royal Canin для кошек, 2 кг',
     (SELECT id FROM categories WHERE name = 'Корма'),
     (SELECT id FROM suppliers WHERE name = 'ООО «ЗооКорм»'),
     1890.00, 24, 'Полнорационный сухой корм для взрослых кошек.'),
    ('Корм Purina Pro Plan для собак, 3 кг',
     (SELECT id FROM categories WHERE name = 'Корма'),
     (SELECT id FROM suppliers WHERE name = 'ООО «ПетПродукт»'),
     2450.00, 12, 'Сухой корм для собак средних пород, с курицей.'),
    ('Корм Whiskas для кошек, 1,5 кг',
     (SELECT id FROM categories WHERE name = 'Корма'),
     (SELECT id FROM suppliers WHERE name = 'ООО «ЗооКорм»'),
     890.00, 40, 'Сухой корм с говядиной для взрослых кошек.'),
    ('Корм Pedigree для собак, 2 кг',
     (SELECT id FROM categories WHERE name = 'Корма'),
     (SELECT id FROM suppliers WHERE name = 'ООО «ПетПродукт»'),
     1120.00, 3, 'Сухой корм для взрослых собак мелких пород.'),
    ('Лакомство Temptations для кошек',
     (SELECT id FROM categories WHERE name = 'Лакомства'),
     (SELECT id FROM suppliers WHERE name = 'ООО «ЗооКорм»'),
     349.00, 55, 'Хрустящие подушечки с курицей, 60 г.'),
    ('Лакомство Dentastix для собак',
     (SELECT id FROM categories WHERE name = 'Лакомства'),
     (SELECT id FROM suppliers WHERE name = 'ООО «ПетПродукт»'),
     429.00, 4, 'Зубочистки для собак, 7 шт. в упаковке.'),
    ('Игрушка «Мышка» с кошачьей мятой',
     (SELECT id FROM categories WHERE name = 'Игрушки'),
     (SELECT id FROM suppliers WHERE name = 'ООО «Лапки Дома»'),
     259.00, 32, 'Мягкая игрушка для активных игр кошек.'),
    ('Мяч резиновый для собак',
     (SELECT id FROM categories WHERE name = 'Игрушки'),
     (SELECT id FROM suppliers WHERE name = 'ООО «Лапки Дома»'),
     319.00, 18, 'Прыгучий мяч диаметром 7 см.'),
    ('Канат для перетягивания',
     (SELECT id FROM categories WHERE name = 'Игрушки'),
     (SELECT id FROM suppliers WHERE name = 'ООО «Лапки Дома»'),
     499.00, 9, 'Игрушка для собак из плотного хлопкового каната.'),
    ('Когтеточка настенная',
     (SELECT id FROM categories WHERE name = 'Аксессуары'),
     (SELECT id FROM suppliers WHERE name = 'ООО «Лапки Дома»'),
     1290.00, 7, 'Настенная когтеточка из сизаля, 50 см.'),
    ('Переноска пластиковая 50×33×32 см',
     (SELECT id FROM categories WHERE name = 'Аксессуары'),
     (SELECT id FROM suppliers WHERE name = 'ООО «АкваМир»'),
     1690.00, 5, 'Переноска для кошек и мелких собак с ручкой.'),
    ('Лежанка для кошек, 50 см',
     (SELECT id FROM categories WHERE name = 'Аксессуары'),
     (SELECT id FROM suppliers WHERE name = 'ООО «Лапки Дома»'),
     1490.00, 6, 'Мягкая лежанка с бортиками, съёмный чехол.'),
    ('Ошейник с поводком',
     (SELECT id FROM categories WHERE name = 'Аксессуары'),
     (SELECT id FROM suppliers WHERE name = 'ООО «Лапки Дома»'),
     690.00, 21, 'Комплект: нейлоновый ошейник и поводок 1,5 м.'),
    ('Наполнитель комкующийся, 10 л',
     (SELECT id FROM categories WHERE name = 'Наполнители'),
     (SELECT id FROM suppliers WHERE name = 'ООО «АкваМир»'),
     749.00, 28, 'Бентонитовый наполнитель с нейтрализатором запаха.'),
    ('Наполнитель древесный, 15 л',
     (SELECT id FROM categories WHERE name = 'Наполнители'),
     (SELECT id FROM suppliers WHERE name = 'ООО «АкваМир»'),
     549.00, 2, 'Прессованные древесные гранулы для кошачьего туалета.'),
    ('Шампунь для собак, 300 мл',
     (SELECT id FROM categories WHERE name = 'Средства ухода'),
     (SELECT id FROM suppliers WHERE name = 'ООО «ПетПродукт»'),
     459.00, 16, 'Гипоаллергенный шампунь для щенков и взрослых собак.'),
    ('Кондиционер для шерсти кошек',
     (SELECT id FROM categories WHERE name = 'Средства ухода'),
     (SELECT id FROM suppliers WHERE name = 'ООО «ПетПродукт»'),
     529.00, 11, 'Облегчает расчёсывание и придаёт блеск шерсти.'),
    ('Щётка-пуходёрка',
     (SELECT id FROM categories WHERE name = 'Средства ухода'),
     (SELECT id FROM suppliers WHERE name = 'ООО «Лапки Дома»'),
     399.00, 14, 'Щётка для вычёсывания подшёрстка.'),
    ('Зубная паста для собак',
     (SELECT id FROM categories WHERE name = 'Средства ухода'),
     (SELECT id FROM suppliers WHERE name = 'ООО «ПетПродукт»'),
     359.00, 5, 'Паста со вкусом мяса для ухода за зубами.'),
    ('Поилка автоматическая, 1,5 л',
     (SELECT id FROM categories WHERE name = 'Аксессуары'),
     (SELECT id FROM suppliers WHERE name = 'ООО «АкваМир»'),
     990.00, 8, 'Поилка с дозатором для кошек и мелких собак.');

-- Продажи за последние три недели (для главного экрана и отчётов)
INSERT INTO sales (product_id, employee_id, quantity, price, total, sold_at)
SELECT p.id,
       (SELECT id FROM users WHERE login = CASE WHEN p.id % 3 = 0 THEN 'admin' ELSE 'employee' END),
       1 + (p.id % 3),
       p.price,
       p.price * (1 + (p.id % 3)),
       NOW() - ((p.id % 18) || ' days')::interval - ((p.id % 7) || ' hours')::interval
FROM products p
WHERE p.id % 4 <> 0;

-- Несколько продаж за текущий день (чтобы главный экран был показательным)
INSERT INTO sales (product_id, employee_id, quantity, price, total, sold_at)
SELECT p.id,
       (SELECT id FROM users WHERE login = 'employee'),
       1,
       p.price,
       p.price,
       NOW() - ((p.id % 6) || ' hours')::interval
FROM products p
WHERE p.id IN (1, 2, 5, 7, 9);

-- Заказы покупателей
DO $$
DECLARE
    order_id INTEGER;
BEGIN
    INSERT INTO orders (customer_id, employee_id, status, created_at)
    SELECT c.id, u.id, 'done', NOW() - INTERVAL '12 days'
    FROM customers c, users u
    WHERE c.full_name = 'Иванов Пётр Сергеевич' AND u.login = 'employee'
    RETURNING id INTO order_id;

    INSERT INTO order_items (order_id, product_id, quantity, price)
    SELECT order_id, p.id, 1, p.price FROM products p
    WHERE p.name IN ('Корм Royal Canin для кошек, 2 кг', 'Игрушка «Мышка» с кошачьей мятой');

    INSERT INTO orders (customer_id, employee_id, status, created_at)
    SELECT c.id, u.id, 'ready', NOW() - INTERVAL '4 days'
    FROM customers c, users u
    WHERE c.full_name = 'Смирнова Ольга Викторовна' AND u.login = 'employee'
    RETURNING id INTO order_id;

    INSERT INTO order_items (order_id, product_id, quantity, price)
    SELECT order_id, p.id, 2, p.price FROM products p
    WHERE p.name = 'Наполнитель комкующийся, 10 л';

    INSERT INTO orders (customer_id, employee_id, status, created_at)
    SELECT c.id, u.id, 'processing', NOW() - INTERVAL '2 days'
    FROM customers c, users u
    WHERE c.full_name = 'Кузнецов Дмитрий Андреевич' AND u.login = 'admin'
    RETURNING id INTO order_id;

    INSERT INTO order_items (order_id, product_id, quantity, price)
    SELECT order_id, p.id, 1, p.price FROM products p
    WHERE p.name IN ('Корм Purina Pro Plan для собак, 3 кг', 'Ошейник с поводком');

    INSERT INTO orders (customer_id, employee_id, status, created_at)
    SELECT c.id, u.id, 'new', NOW() - INTERVAL '6 hours'
    FROM customers c, users u
    WHERE c.full_name = 'Соколова Мария Игоревна' AND u.login = 'employee'
    RETURNING id INTO order_id;

    INSERT INTO order_items (order_id, product_id, quantity, price)
    SELECT order_id, p.id, 1, p.price FROM products p
    WHERE p.name = 'Лежанка для кошек, 50 см';

    INSERT INTO orders (customer_id, employee_id, status, created_at)
    SELECT c.id, u.id, 'cancelled', NOW() - INTERVAL '9 days'
    FROM customers c, users u
    WHERE c.full_name = 'Морозов Артём Владимирович' AND u.login = 'admin'
    RETURNING id INTO order_id;

    INSERT INTO order_items (order_id, product_id, quantity, price)
    SELECT order_id, p.id, 3, p.price FROM products p
    WHERE p.name = 'Лакомство Temptations для кошек';
END $$;
