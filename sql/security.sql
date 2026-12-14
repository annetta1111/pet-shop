-- Привилегии СУБД для приложения «Зоомагазин».
-- Выполняется после schema.sql от имени администратора PostgreSQL.
--
-- Приложение работает не под суперпользователем postgres, а под
-- ограниченной ролью pet_shop_app. Роль создаёт init_db.py.
-- Здесь ей выдаются права только на работу с данными.

-- Подключение к текущей базе и работа в схеме public.
DO $$
BEGIN
    EXECUTE format('GRANT CONNECT ON DATABASE %I TO pet_shop_app', current_database());
END;
$$;
GRANT USAGE ON SCHEMA public TO pet_shop_app;

-- Чтение и изменение данных во всех таблицах.
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO pet_shop_app;

-- Последовательности нужны для автоматических id (SERIAL).
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO pet_shop_app;

-- Права для таблиц, которые могут быть созданы позже.
ALTER DEFAULT PRIVILEGES IN SCHEMA public
    GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO pet_shop_app;
ALTER DEFAULT PRIVILEGES IN SCHEMA public
    GRANT USAGE, SELECT ON SEQUENCES TO pet_shop_app;
