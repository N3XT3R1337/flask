import flask
from flask.globals import app_ctx
from flask.sessions import SecureCookieSessionInterface
from flask.sessions import SessionInterface


def test_open_session_with_endpoint():
    """If request.endpoint (or other URL matching behavior) is needed
    while loading the session, RequestContext.match_request() can be
    called manually.
    """

    class MySessionInterface(SessionInterface):
        def save_session(self, app, session, response):
            pass

        def open_session(self, app, request):
            app_ctx.match_request()
            assert request.endpoint is not None

    app = flask.Flask(__name__)
    app.session_interface = MySessionInterface()

    @app.get("/")
    def index():
        return "Hello, World!"

    response = app.test_client().get("/")
    assert response.status_code == 200


def test_open_session_with_corrupted_payload():
    """A session cookie with a valid signature but corrupted payload
    should not cause a 500 error. It should return a new empty session.
    """
    app = flask.Flask(__name__)
    app.secret_key = "testing-secret"

    @app.get("/")
    def index():
        return "Hello, World!"

    si = SecureCookieSessionInterface()
    s = si.get_signing_serializer(app)

    # Sign raw bytes that are not valid JSON to trigger BadPayload
    # (valid signature, but the payload cannot be deserialized).
    bad_cookie = s.make_signer().sign(b"not-valid-payload").decode()

    client = app.test_client()
    client.set_cookie(si.get_cookie_name(app), bad_cookie)
    response = client.get("/")
    assert response.status_code == 200
