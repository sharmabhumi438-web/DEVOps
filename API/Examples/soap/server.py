from spyne import Application, rpc, ServiceBase, Integer, Unicode
from spyne.protocol.soap import Soap11
from spyne.server.wsgi import WsgiApplication
from wsgiref.simple_server import make_server

class UserService(ServiceBase):
    @rpc(Integer, _returns=Unicode)
    def get_user(ctx, id):
        return "Alice"

app = Application([UserService], "example.users", in_protocol=Soap11(), out_protocol=Soap11())
print("SOAP on http://localhost:8000 (WSDL at /?wsdl)")
make_server("0.0.0.0", 8000, WsgiApplication(app)).serve_forever()
