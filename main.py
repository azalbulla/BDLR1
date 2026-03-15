import mysql.connector
import logging
import csv

logging.basicConfig(filename = 'pz.log', filemode = 'w', level=logging.INFO)

db_config= {
    'user':'j30084097_13418',
    'password':'pPS090207/()',
    'host':'srv221-h-st.jino.ru',
    'database': 'j30084097_13418'
}


class SQLTable:
    def __init__(self, db_config, table_name):
        self.db_config = db_config
        self.table_name = table_name
        self.connection = None
        self.cursor = None
        self.columns = []
        self.connect()

    def connect(self):
        try:
            self.connection = mysql.connector.connect(**self.db_config)
            if self.connection.is_connected():
                self.cursor = self.connection.cursor(dictionary = True)
                logging.info("Подключение к базе данных MySQL успешно установлено")
                self._update_column_names()
                return self.connection
        except Exception as e:
            logging.error(f"Ошибка подключения к базе данных: {e}")
            raise e

    def disconnect(self):
        """Закрыть соединение"""
        if self.cursor:
            self.cursor.close()
        if self.connection:
            self.connection.close()
            logging.info("Соединение закрыто")

    def __enter__(self):
        self.connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.disconnect()

    def _update_column_names(self):
        try:
            self.cursor.execute(f"SHOW COLUMNS FROM {self.table_name}")
            self.columns = [row['Field'] for row in self.cursor.fetchall()]
        except Exception as e:
            logging.error(f"Ошибка при получении списка колонок: {e}")

    def _check_table_exists(self):
        self.cursor.execute("SHOW TABLES LIKE %s", (self.table_name,))
        return self.cursor.fetchone() is not None

    def _find_primary_key(self):
        self.cursor.execute(f"SHOW KEYS FROM {self.table_name} WHERE Key_name = 'PRIMARY'")
        result = self.cursor.fetchone()
        return result['Column_name'] if result else None

    def _log(self, query, params=None):
        logging.info(f"Query: {query} | Params: {params}")

    # CREATE
    def create_table(self, name, columns):
        """Создать таблицу. columns = {'name': 'VARCHAR(100)', 'age': 'INT'}"""
        cols = ', '.join([f"{k} {v}" for k, v in columns.items()])
        query = f"CREATE TABLE IF NOT EXISTS {name} (id INT AUTO_INCREMENT PRIMARY KEY, {cols})"
        self._log(query, ())
        self.cursor.execute(query)
        self.connection.commit()
        self.table_name = name
        self._update_column_names()

    def insert(self, table, data):
        """Вставить одну запись. Возвращает ID."""
        columns = ', '.join(data.keys())
        placeholders = ', '.join(['%s'] * len(data))
        query = f"INSERT INTO {table} ({columns}) VALUES ({placeholders})"
        self._log(query, list(data.values()))
        self.cursor.execute(query, list(data.values()))
        self.connection.commit()
        return self.cursor.lastrowid

    def insert_many(self, table, rows):
        """Вставить несколько записей. Возвращает количество."""
        if not rows:
            return 0
        columns = ', '.join(rows[0].keys())
        placeholders = ', '.join(['%s'] * len(rows[0]))
        query = f"INSERT INTO {table} ({columns}) VALUES ({placeholders})"
        values = [list(row.values()) for row in rows]
        self._log(query, values)
        self.cursor.executemany(query, values)
        self.connection.commit()
        return self.cursor.rowcount

    # READ
    def select(self, table, columns='*', where=None, order_by=None, limit=None):
        """Выбрать записи. Возвращает список словарей."""
        query = f"SELECT {columns} FROM {table}"
        params = []

        if where:
            conditions = ' AND '.join([f"{k} = %s" for k in where.keys()])
            query += f" WHERE {conditions}"
            params = list(where.values())

        if order_by:
            query += f" ORDER BY {order_by}"

        if limit:
            query += f" LIMIT {limit}"

        self._log(query, params)
        self.cursor.execute(query, params)
        return self.cursor.fetchall()

    def select_one(self, table, columns='*', where=None):
        """Выбрать одну запись."""
        results = self.select(table, columns, where, limit=1)
        return results[0] if results else None

    # === UPDATE ===
    def update(self, table, data, where):
        """Обновить записи. Возвращает количество."""
        set_clause = ', '.join([f"{k} = %s" for k in data.keys()])
        where_clause = ' AND '.join([f"{k} = %s" for k in where.keys()])
        query = f"UPDATE {table} SET {set_clause} WHERE {where_clause}"
        self._log(query, list(data.values()) + list(where.values()))
        self.cursor.execute(query, list(data.values()) + list(where.values()))
        self.connection.commit()
        return self.cursor.rowcount

    # === DELETE ===
    def delete(self, table, where):
        """Удалить записи. Возвращает количество."""
        where_clause = ' AND '.join([f"{k} = %s" for k in where.keys()])
        query = f"DELETE FROM {table} WHERE {where_clause}"
        self._log(query, list(where.values()))
        self.cursor.execute(query, list(where.values()))
        self.connection.commit()
        return self.cursor.rowcount

    def select_ordered(self, table, column, order="ASC"):
        """
        Вывод конкретного столбца по возрастанию/убыванию
        :param table: имя таблицы
        :param column: столбец для сортировки
        :param order: порядок сортировки
        :return: список строк таблицы
        """
        try:
            query = f"SELECT * FROM {table} ORDER BY {column} {order}"
            self._log(query)
            self.cursor.execute(query)
            result = self.cursor.fetchall()
            logging.info(f"select_ordered: Получено {len(result)} записей из {table}")
            return result
        except Exception as e:
            logging.error(f"Ошибка в select_ordered: {e}")
            raise e


    def select_id_range(self, table, start_id, end_id):
        """
        Вывод диапазона строк по id
        :param table: имя таблицы
        :param start_id: начальный id диапазона
        :param end_id: конечный id диапазона
        :return: список строк таблицы
        """
        try:
            query = f"SELECT * FROM {table} WHERE id BETWEEN %s AND %s"
            self._log(query, (start_id, end_id))
            self.cursor.execute(query, (start_id, end_id))
            result = self.cursor.fetchall()
            logging.info(f"select_id_range: Получено {len(result)} записей из {table}")
            return result  # вернет список словарей

        except Exception as e:
            logging.error(f"Ошибка в select_id_range: {e}")
            raise e


    def delete_id_range(self, table, start_id, end_id):
        """
        Удаление диапазона строк по id
        :param table: имя таблицы
        :param start_id: начальный id диапазона
        :param end_id: конечный id диапазона
        """

        try:
            query = f"DELETE FROM {table} WHERE id BETWEEN %s AND %s"
            self._log(query, (start_id, end_id))
            self.cursor.execute(query, (start_id, end_id))
            self.connection.commit()
            deleted = self.cursor.rowcount
            logging.info(f"delete_id_range: Удалено {deleted} записей из {table}")
            return deleted
        except Exception as e:
            logging.error(f"Ошибка в delete_id_range: {e}")
            self.connection.rollback()
            raise e


    def show_structure(self, table):
        """
        Вывод структуры таблицы
        :param table: имя таблицы
        :return: список строк со структурой таблицы
        """
        try:
            query = f"DESCRIBE {table}"
            self._log(query)
            self.cursor.execute(query)
            result = self.cursor.fetchall()
            print("Структура таблицы:")
            for row in result:
                print(row)
            logging.info(f"show_structure: Получена структура таблицы {table}")
            return result
        except Exception as e:
            logging.error(f"Ошибка в show_structure: {e}")
            print(f"Ошибка: {e}")
            raise e



    def find_by_value(self, table, column, value):
        """
        Вывод строки содержащей значение в конкретном столбце
        :param table: имя таблице
        :param column: столбец для поиска
        :param value: значение, которое необходимо найти
        :return:
        """
        try:
            query = f"SELECT * FROM {table} WHERE {column} = %s"
            self._log(query, (value,))
            self.cursor.execute(query, (value,))
            result = self.cursor.fetchall()
            logging.info(f"find_by_value: Найдено {len(result)} записей в {table}")
            return result
        except Exception as e:
            logging.error(f"Ошибка в find_by_value: {e}")
            raise e

    def drop_table(self, table):
        """Удаление таблицы"""
        try:
            query = f"DROP TABLE IF EXISTS {table}"
            self._log(query)
            self.cursor.execute(query)
            self.connection.commit()
            logging.info(f"drop_table: Таблица {table} удалена")
            return True
        except Exception as e:
            logging.error(f"Ошибка в drop_table: {e}")
            raise e


    def add_column(self, table, column_definition):
        """
        Добавление нового столбца
        :param table: имя таблицы
        :param column_definition: описание столбца
        """
        try:
            query = f"ALTER TABLE {table} ADD COLUMN {column_definition}"
            self._log(query)
            self.cursor.execute(query)
            self.connection.commit()
            logging.info(f"add_column: Столбец добавлен в таблицу {table}")
            if table == self.table_name:
                self._update_column_names()
        except Exception as e:
            logging.error(f"Ошибка в add_column: {e}")
            raise e


    def drop_column(self, table, column_name):
        """
        удаление столбца
        :param table: имя таблицы
        :param column_name: столбец для удаления
        """
        try:
            query = f"ALTER TABLE {table} DROP COLUMN {column_name}"
            self._log(query)
            self.cursor.execute(query)
            self.connection.commit()
            logging.info(f"drop_column: Столбец {column_name} удалён из таблицы {table}")
            if table == self.table_name:
                self._update_column_names()
        except Exception as e:
            logging.error(f"Ошибка в drop_column: {e}")
            raise e

    def export_csv(self, table, filename):
        """
        экспорт в CSV
        :param table: имя таблицы
        :param filename: имя файла
        :return:
        """
        try:
            data = self.select(table)

            if not data:
                print("Нет данных для экспорта")
                return

            with open(filename, "w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=data[0].keys())
                writer.writeheader()
                writer.writerows(data)

            logging.info(f"export_csv: Экспортировано {len(data)} записей из {table} в {filename}")
        except Exception as e:
            logging.error(f"Ошибка в export_csv: {e}")
            raise e

    def import_csv(self, table, filename):
        """
        импорт из CSV
        :param table: имя таблицы
        :param filename: имя файла
        """
        try:
            imported = 0
            with open(filename, newline="", encoding="utf-8") as f:
                reader = csv.DictReader(f)

                for row in reader:
                    self.insert(table, row)
                    imported += 1

            logging.info(f"import_csv: Импортировано {imported} записей в таблицу {table}")
        except Exception as e:
            logging.error(f"Ошибка в import_csv: {e}")
            raise e


#ПРИМЕР ПОЛЬЗОВАНИЯ

if __name__ == '__main__':
    db_config = {
        'user': 'j30084097_13418',
        'password': 'pPS090207/()',
        'host': 'srv221-h-st.jino.ru',
        'database': 'j30084097_13418'
    }
    with SQLTable(db_config, 'students') as db:
        # Удаляем таблицу в начале, чтобы начать с чистого листа
        db.drop_table('students')

    with SQLTable(db_config, 'students') as db:
        # Создание таблицы
        db.create_table('students', {
            'name': 'VARCHAR(100)',
            'age': 'INT',
            'grade': 'VARCHAR(10)'
        })

        # Вставка одной записи
        new_id = db.insert('students', {'name': 'Анна', 'age': 20, 'grade': 'A'})
        print(f"Добавлен студент с ID: {new_id}")

        # Вставка нескольких записей
        rows = [
            {'name': 'Иван', 'age': 21, 'grade': 'B'},
            {'name': 'Мария', 'age': 19, 'grade': 'A'},
            {'name': 'Петр', 'age': 22, 'grade': 'C'}
        ]
        db.insert_many('students', rows)
        print(f"Добавлено {len(rows)} студентов")

        print("\nВсе студенты:")
        all_students = db.select('students')
        for student in all_students:
            print(f"ID: {student['id']}, {student['name']}, {student['age']} лет, оценка: {student['grade']}")


        #Метод 1
        print("\nСортировка по убыванию оценок")
        sorted_students = db.select_ordered('students', 'grade', 'DESC')
        for student in sorted_students:
            print(f"{student['name']} - оценка: {student['grade']}")

        #Метод 2
        print("\nДиапазон ID от 1 до 3")
        range_students = db.select_id_range('students', 1, 3)
        for student in range_students:
            print(f"ID {student['id']}: {student['name']}")

        #Метод 5
        print("\nПоиск студента по имени 'Иван'")
        found = db.find_by_value('students', 'name', 'Иван')
        for student in found:
            print(f"Найден: {student['name']}, возраст: {student['age']}")

        #Метод 4
        db.show_structure('students')

        #Метод 7
        print("\nДобавление столбца 'phone'")
        db.add_column('students', 'phone VARCHAR(100)')
        db.show_structure('students')

        #обновим данные с новым столбцом
        db.update('students', {'phone': '+7-999-123-45-67'}, {'name': 'Иван'})

        print("\nНовые данные")
        students_with_phone = db.select('students')
        for student in students_with_phone:
            phone = student.get('phone', 'нет phone')
            print(f"{student['name']}: {phone}")

        #Метод 8
        print("\nЭкспорт в CSV")
        db.export_csv('students', 'students_backup.csv')

        #Метод 3
        print("\nУдаление студентов с ID от 2 до 3")
        deleted = db.delete_id_range('students', 2, 3)
        print(f"Удалено записей: {deleted}")

        #Проверяем остаток
        remaining = db.select('students')
        print(f"Осталось студентов: {len(remaining)}")

        #Метод 8
        print("\nИмпорт из CSV")
        db.cursor.execute("DELETE FROM students")  # очищаем таблицу
        db.connection.commit()
        db.import_csv('students', 'students_backup.csv')

        #Проверка после импорта
        after_import = db.select('students')
        print(f"После импорта студентов: {len(after_import)}")

        #Метод 7
        print("\nУдаление столбца 'phone'")
        db.drop_column('students', 'phone')
        print("\nСтруктура таблицы после удаления столбца 'phone':")
        db.show_structure('students')

        #Метод 6
        print("\nУДАЛЕНИЕ ТАБЛИЦЫ")
        #db.drop_table('students')
        #print("Таблица удалена")
