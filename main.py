from auth.hello import authenticate
from ui.app import launch_app

def main():
    success, message = authenticate()
    print(message)

    if not success:
        return

    launch_app(auth_status=message)

if __name__ == "__main__":
    main()