# Project — Tea Bot

## 1. Что делает бот

Telegram-бот, который сообщает, где находится чай и сколько он стоит. Взаимодействие происходит через кнопки.

## 2. Создание виртуального окружения

Создаём виртуальное окружение:

```powershell
py -m venv .venv
```

Активируем его:

```powershell
.\.venv\Scripts\Activate.ps1
```

если PowerShell ругается на Activate.ps1 («выполнение сценариев отключено»), помогает команда на текущее окно:
```powershell
Set-ExecutionPolicy -Scope Process RemoteSigned
```

Устанавливаем зависимости:

```powershell
pip install -r requirements.txt
```

## 3. Настройка токена

Создаём файл `.env` на основе `.env.example`:

```powershell
Copy-Item .env.example .env
```

Для получения токена необходимо:

1. Открыть @BotFather в Telegram.
2. Ввести команду `/newbot`.
3. Указать имя и username бота.
4. Скопировать полученный токен.
5. Вставить его в файл `.env`:

```env
BOT_TOKEN=ваш_токен
```

## 4. Запуск бота

```powershell
py main.py
```

После запуска необходимо открыть бота в Telegram и ввести команду `/start`.

Для остановки бота нажмите `Ctrl+C` в терминале.