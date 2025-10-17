1. Заполни .env, кроме TREASURY_BUSINESS_ID(позже заполнишь)
2. Скачай FileZilla и подключись к серверу (login: root, port: 22)
3. Зайди в Терминал и введи ssh root@сюдатвойайпи, после тебе предложат использовать фингерпринт просто вбей yes и потом вводи пароль вручную, а после команды:

    sudo apt update
    sudo apt upgrade

4. Перенеси в FileZilla распакованный архив
5. Дальше иди в терминал и вводи:

    cd spy_drainer
    sudo apt install python3 python3-venv python3-pip -y
    python3 -m venv venv
    source venv/bin/activate
    python -m ensurepip --upgrade
    pip install aiogram
    pip install aiosqlite
    pip install sqlalchemy
    pip install python-dotenv
    screen -S drainer -d -m python3 run.py

6. Чтобы чекнуть логи screen -r drainer
7. Подключай бизнес на аккаунт казны и чекай юзернейм в business_connections.json
8. Берешь id бизнес конекта и вставляешь в .env
9. В терминале ctrl + C и вводи опять screen -S drainer -d -m python3 run.py
10. Чтобы выйти из просмотра логов на клаве тыкай ctrl + A, D
