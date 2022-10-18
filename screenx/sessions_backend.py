from django.contrib.sessions.backends.db import SessionStore as SessionBase


class SessionStore(SessionBase):

    def load(self):
        s = self._get_session_from_db()
        if s:
            self.expire_date = s.expire_date
        return self.decode(s.session_data) if s else {}
