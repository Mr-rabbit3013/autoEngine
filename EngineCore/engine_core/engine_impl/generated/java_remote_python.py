# -*- coding:utf-8 -*-
# Time:2024/7/26 17:45
# Author:秋田
# FileName:java_remote_python.py
# SoftWare:PyCharm
import sys

from thrift.Thrift import TType
from thrift.protocol.TProtocol import TProtocolException
from thrift.transport import TTransport

from engine_core.engine_impl.generated.py_java_ttypes import DataException
from engine_core.engine_impl.generated.py_remote_java import PyServiceResponse


class javaCallPythonServiceArgs(object):
    """
    Attributes:
     - serviceCmd

    """

    def __init__(self, serviceCmd=None, ):
        self.thrift_spec = None
        self.serviceCmd = serviceCmd

    def read(self, iprot):
        if iprot._fast_decode is not None and isinstance(iprot.trans,
                                                         TTransport.CReadableTransport) and self.thrift_spec is not None:
            iprot._fast_decode(self, iprot, [self.__class__, self.thrift_spec])
            return
        iprot.readStructBegin()
        while True:
            (fname, ftype, fid) = iprot.readFieldBegin()
            if ftype == TType.STOP:
                break
            if fid == 1:
                if ftype == TType.STRUCT:
                    self.serviceCmd = JavaCmdParam()
                    self.serviceCmd.read(iprot)
                else:
                    iprot.skip(ftype)
            else:
                iprot.skip(ftype)
            iprot.readFieldEnd()
        iprot.readStructEnd()

    def write(self, oprot):
        if oprot._fast_encode is not None and self.thrift_spec is not None:
            oprot.trans.write(oprot._fast_encode(self, [self.__class__, self.thrift_spec]))
            return
        oprot.writeStructBegin('javaCallPythonService_args')
        if self.serviceCmd is not None:
            oprot.writeFieldBegin('serviceCmd', TType.STRUCT, 1)
            self.serviceCmd.write(oprot)
            oprot.writeFieldEnd()
        oprot.writeFieldStop()
        oprot.writeStructEnd()

    def validate(self):
        if self.serviceCmd is None:
            raise TProtocolException(message='Required field serviceCmd is unset!')
        return

    def __repr__(self):
        L = ['%s=%r' % (key, value)
             for key, value in self.__dict__.items()]
        return '%s(%s)' % (self.__class__.__name__, ', '.join(L))

    def __eq__(self, other):
        return isinstance(other, self.__class__) and self.__dict__ == other.__dict__

    def __ne__(self, other):
        return not (self == other)


class javaCallPythonServiceResult(object):
    """
    Attributes:
     - success
     - dataException

    """

    def __init__(self, success=None, dataException=None, ):
        self.thrift_spec = None
        self.success = success
        self.dataException = dataException

    def read(self, iprot):
        if iprot._fast_decode is not None and isinstance(iprot.trans,
                                                         TTransport.CReadableTransport) and self.thrift_spec is not None:
            iprot._fast_decode(self, iprot, [self.__class__, self.thrift_spec])
            return
        iprot.readStructBegin()
        while True:
            (fname, ftype, fid) = iprot.readFieldBegin()
            if ftype == TType.STOP:
                break
            if fid == 0:
                if ftype == TType.STRUCT:
                    self.success = PyServiceResponse()
                    self.success.read(iprot)
                else:
                    iprot.skip(ftype)
            elif fid == 1:
                if ftype == TType.STRUCT:
                    self.dataException = DataException.read(iprot)
                else:
                    iprot.skip(ftype)
            else:
                iprot.skip(ftype)
            iprot.readFieldEnd()
        iprot.readStructEnd()

    def write(self, oprot):
        if oprot._fast_encode is not None and self.thrift_spec is not None:
            oprot.trans.write(oprot._fast_encode(self, [self.__class__, self.thrift_spec]))
            return
        oprot.writeStructBegin('javaCallPythonService_result')
        if self.success is not None:
            oprot.writeFieldBegin('success', TType.STRUCT, 0)
            self.success.write(oprot)
            oprot.writeFieldEnd()
        if self.dataException is not None:
            oprot.writeFieldBegin('dataException', TType.STRUCT, 1)
            self.dataException.write(oprot)
            oprot.writeFieldEnd()
        oprot.writeFieldStop()
        oprot.writeStructEnd()

    def validate(self):
        return

    def __repr__(self):
        L = ['%s=%r' % (key, value)
             for key, value in self.__dict__.items()]
        return '%s(%s)' % (self.__class__.__name__, ', '.join(L))

    def __eq__(self, other):
        return isinstance(other, self.__class__) and self.__dict__ == other.__dict__

    def __ne__(self, other):
        return not (self == other)


class JavaServiceResponse(object):
    """
    Attributes:
     - success
     - res
     - clientId
     - actionId
     - traceId
     - timestamp

    """

    def __init__(self, success=None, res=None, clientId=None, actionId=None, traceId=None, timestamp=None, ):
        self.thrift_spec = None
        self.success = success
        self.res = res
        self.clientId = clientId
        self.actionId = actionId
        self.traceId = traceId
        self.timestamp = timestamp

    def read(self, iprot):
        if iprot._fast_decode is not None and isinstance(iprot.trans,
                                                         TTransport.CReadableTransport) and self.thrift_spec is not None:
            iprot._fast_decode(self, iprot, [self.__class__, self.thrift_spec])
            return
        iprot.readStructBegin()
        while True:
            (fname, ftype, fid) = iprot.readFieldBegin()
            if ftype == TType.STOP:
                break
            if fid == 1:
                if ftype == TType.BOOL:
                    self.success = iprot.readBool()
                else:
                    iprot.skip(ftype)
            elif fid == 2:
                if ftype == TType.STRING:
                    self.res = iprot.readString().decode('utf-8', errors='replace') if sys.version_info[
                                                                                           0] == 2 else iprot.readString()
                else:
                    iprot.skip(ftype)
            elif fid == 3:
                if ftype == TType.STRING:
                    self.clientId = iprot.readString().decode('utf-8', errors='replace') if sys.version_info[
                                                                                                0] == 2 else iprot.readString()
                else:
                    iprot.skip(ftype)
            elif fid == 4:
                if ftype == TType.STRING:
                    self.actionId = iprot.readString().decode('utf-8', errors='replace') if sys.version_info[
                                                                                                0] == 2 else iprot.readString()
                else:
                    iprot.skip(ftype)
            elif fid == 5:
                if ftype == TType.STRING:
                    self.traceId = iprot.readString().decode('utf-8', errors='replace') if sys.version_info[
                                                                                               0] == 2 else iprot.readString()
                else:
                    iprot.skip(ftype)
            elif fid == 6:
                if ftype == TType.STRING:
                    self.timestamp = iprot.readString().decode('utf-8', errors='replace') if sys.version_info[
                                                                                                 0] == 2 else iprot.readString()
                else:
                    iprot.skip(ftype)
            else:
                iprot.skip(ftype)
            iprot.readFieldEnd()
        iprot.readStructEnd()

    def write(self, oprot):
        if oprot._fast_encode is not None and self.thrift_spec is not None:
            oprot.trans.write(oprot._fast_encode(self, [self.__class__, self.thrift_spec]))
            return
        oprot.writeStructBegin('JavaServiceResponse')
        if self.success is not None:
            oprot.writeFieldBegin('success', TType.BOOL, 1)
            oprot.writeBool(self.success)
            oprot.writeFieldEnd()
        if self.res is not None:
            oprot.writeFieldBegin('res', TType.STRING, 2)
            oprot.writeString(self.res.encode('utf-8') if sys.version_info[0] == 2 else self.res)
            oprot.writeFieldEnd()
        if self.clientId is not None:
            oprot.writeFieldBegin('clientId', TType.STRING, 3)
            oprot.writeString(self.clientId.encode('utf-8') if sys.version_info[0] == 2 else self.clientId)
            oprot.writeFieldEnd()
        if self.actionId is not None:
            oprot.writeFieldBegin('actionId', TType.STRING, 4)
            oprot.writeString(self.actionId.encode('utf-8') if sys.version_info[0] == 2 else self.actionId)
            oprot.writeFieldEnd()
        if self.traceId is not None:
            oprot.writeFieldBegin('traceId', TType.STRING, 5)
            oprot.writeString(self.traceId.encode('utf-8') if sys.version_info[0] == 2 else self.traceId)
            oprot.writeFieldEnd()
        if self.timestamp is not None:
            oprot.writeFieldBegin('timestamp', TType.STRING, 6)
            oprot.writeString(self.timestamp.encode('utf-8') if sys.version_info[0] == 2 else self.timestamp)
            oprot.writeFieldEnd()
        oprot.writeFieldStop()
        oprot.writeStructEnd()

    def validate(self):
        return

    def __repr__(self):
        L = ['%s=%r' % (key, value)
             for key, value in self.__dict__.items()]
        return '%s(%s)' % (self.__class__.__name__, ', '.join(L))

    def __eq__(self, other):
        return isinstance(other, self.__class__) and self.__dict__ == other.__dict__

    def __ne__(self, other):
        return not (self == other)


class JavaCmdParam(object):
    """
    Attributes:
     - clientId
     - actionId
     - traceId
     - timestamp
     - params

    """

    def __init__(self, clientId=None, actionId=None, traceId=None, timestamp=None, params=None, ):
        self.thrift_spec = None
        self.clientId = clientId
        self.actionId = actionId
        self.traceId = traceId
        self.timestamp = timestamp
        self.params = params

    def read(self, iprot):
        if iprot._fast_decode is not None and isinstance(iprot.trans,
                                                         TTransport.CReadableTransport) and self.thrift_spec is not None:
            iprot._fast_decode(self, iprot, [self.__class__, self.thrift_spec])
            return
        iprot.readStructBegin()
        while True:
            (fname, ftype, fid) = iprot.readFieldBegin()
            if ftype == TType.STOP:
                break
            if fid == 1:
                if ftype == TType.STRING:
                    self.clientId = iprot.readString().decode('utf-8', errors='replace') if sys.version_info[
                                                                                                0] == 2 else iprot.readString()
                else:
                    iprot.skip(ftype)
            elif fid == 2:
                if ftype == TType.STRING:
                    self.actionId = iprot.readString().decode('utf-8', errors='replace') if sys.version_info[
                                                                                                0] == 2 else iprot.readString()
                else:
                    iprot.skip(ftype)
            elif fid == 3:
                if ftype == TType.STRING:
                    self.traceId = iprot.readString().decode('utf-8', errors='replace') if sys.version_info[
                                                                                               0] == 2 else iprot.readString()
                else:
                    iprot.skip(ftype)
            elif fid == 4:
                if ftype == TType.STRING:
                    self.timestamp = iprot.readString().decode('utf-8', errors='replace') if sys.version_info[
                                                                                                 0] == 2 else iprot.readString()
                else:
                    iprot.skip(ftype)
            elif fid == 5:
                if ftype == TType.STRING:
                    self.params = iprot.readString().decode('utf-8', errors='replace') if sys.version_info[
                                                                                              0] == 2 else iprot.readString()
                else:
                    iprot.skip(ftype)
            else:
                iprot.skip(ftype)
            iprot.readFieldEnd()
        iprot.readStructEnd()

    def write(self, oprot):
        if oprot._fast_encode is not None and self.thrift_spec is not None:
            oprot.trans.write(oprot._fast_encode(self, [self.__class__, self.thrift_spec]))
            return
        oprot.writeStructBegin('JavaCmdParam')
        if self.clientId is not None:
            oprot.writeFieldBegin('clientId', TType.STRING, 1)
            oprot.writeString(self.clientId.encode('utf-8') if sys.version_info[0] == 2 else self.clientId)
            oprot.writeFieldEnd()
        if self.actionId is not None:
            oprot.writeFieldBegin('actionId', TType.STRING, 2)
            oprot.writeString(self.actionId.encode('utf-8') if sys.version_info[0] == 2 else self.actionId)
            oprot.writeFieldEnd()
        if self.traceId is not None:
            oprot.writeFieldBegin('traceId', TType.STRING, 3)
            oprot.writeString(self.traceId.encode('utf-8') if sys.version_info[0] == 2 else self.traceId)
            oprot.writeFieldEnd()
        if self.timestamp is not None:
            oprot.writeFieldBegin('timestamp', TType.STRING, 4)
            oprot.writeString(self.timestamp.encode('utf-8') if sys.version_info[0] == 2 else self.timestamp)
            oprot.writeFieldEnd()
        if self.params is not None:
            oprot.writeFieldBegin('params', TType.STRING, 5)
            oprot.writeString(self.params.encode('utf-8') if sys.version_info[0] == 2 else self.params)
            oprot.writeFieldEnd()
        oprot.writeFieldStop()
        oprot.writeStructEnd()

    def validate(self):
        return

    def __repr__(self):
        L = ['%s=%r' % (key, value)
             for key, value in self.__dict__.items()]
        return '%s(%s)' % (self.__class__.__name__, ', '.join(L))

    def __eq__(self, other):
        return isinstance(other, self.__class__) and self.__dict__ == other.__dict__

    def __ne__(self, other):
        return not (self == other)
