import grpc, user_pb2, user_pb2_grpc
stub = user_pb2_grpc.UserServiceStub(grpc.insecure_channel("localhost:50051"))
print(stub.GetUser(user_pb2.UserRequest(id=1)))
