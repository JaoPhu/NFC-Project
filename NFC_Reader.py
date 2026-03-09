from smartcard.scard import *
from smartcard.util import toHexString
import smartcard.util
from smartcard.ATR import ATR
from smartcard.CardType import AnyCardType
from smartcard.CardRequest import CardRequest
from smartcard.CardConnectionObserver import CardConnectionObserver
import time
import struct
import array

'''
RFID/NFC Reader/Writer: ACR122U-A9
Supported Frequency: 13.56MHz
Supported ISO: 14443-4A/B, ISO 18092.
Additional Supported Standards: Mifare, FeliCa, four types of NFC.
Documentation: http://downloads.acs.com.hk/drivers/en/API-ACR122U-2.02.pdf


Definitions:
ISO/IEC 14443 Identification cards -- Contactless integrated circuit cards -- Proximity cards is an international standard that defines proximity cards used for identification, and the transmission protocols for communicating with it.
(ATR) Answer To Reset: is a message output by a contact Smart Card conforming to ISO/IEC 7816 standards, following electrical reset of the card's chip by a card reader.
PCD: proximity coupling device (the card reader)
PICC: proximity integrated circuit card


'''
VERBOSE = False

attributes = {
	SCARD_ATTR_ATR_STRING: 'SCARD_ATTR_ATR_STRING',
	SCARD_ATTR_CHANNEL_ID: 'SCARD_ATTR_CHANNEL_ID',
	SCARD_ATTR_CHARACTERISTICS: 'SCARD_ATTR_CHARACTERISTICS',
	SCARD_ATTR_CURRENT_BWT: 'SCARD_ATTR_CURRENT_BWT',
	SCARD_ATTR_CURRENT_CWT: 'SCARD_ATTR_CURRENT_CWT',
	SCARD_ATTR_CURRENT_EBC_ENCODING: 'SCARD_ATTR_CURRENT_EBC_ENCODING',
	SCARD_ATTR_CURRENT_F: 'SCARD_ATTR_CURRENT_F',
	SCARD_ATTR_CURRENT_IFSC: 'SCARD_ATTR_CURRENT_IFSC',
	SCARD_ATTR_CURRENT_IFSD: 'SCARD_ATTR_CURRENT_IFSD',
	SCARD_ATTR_CURRENT_IO_STATE: 'SCARD_ATTR_CURRENT_IO_STATE',
	SCARD_ATTR_DEFAULT_DATA_RATE: 'SCARD_ATTR_DEFAULT_DATA_RATE',
	SCARD_ATTR_DEVICE_FRIENDLY_NAME_A: 'SCARD_ATTR_DEVICE_FRIENDLY_NAME_A',
	SCARD_ATTR_DEVICE_FRIENDLY_NAME_W: 'SCARD_ATTR_DEVICE_FRIENDLY_NAME_W',
	SCARD_ATTR_DEVICE_SYSTEM_NAME_A: 'SCARD_ATTR_DEVICE_SYSTEM_NAME_A',
	SCARD_ATTR_DEVICE_SYSTEM_NAME_W: 'SCARD_ATTR_DEVICE_SYSTEM_NAME_W',
	SCARD_ATTR_DEVICE_UNIT: 'SCARD_ATTR_DEVICE_UNIT',
	SCARD_ATTR_ESC_AUTHREQUEST: 'SCARD_ATTR_ESC_AUTHREQUEST',
	SCARD_ATTR_EXTENDED_BWT: 'SCARD_ATTR_EXTENDED_BWT',
	SCARD_ATTR_ICC_INTERFACE_STATUS: 'SCARD_ATTR_ICC_INTERFACE_STATUS',
	SCARD_ATTR_ICC_PRESENCE: 'SCARD_ATTR_ICC_PRESENCE',
	SCARD_ATTR_ICC_TYPE_PER_ATR: 'SCARD_ATTR_ICC_TYPE_PER_ATR',
	SCARD_ATTR_MAXINPUT: 'SCARD_ATTR_MAXINPUT',
	SCARD_ATTR_MAX_CLK: 'SCARD_ATTR_MAX_CLK',
	SCARD_ATTR_MAX_DATA_RATE: 'SCARD_ATTR_MAX_DATA_RATE',
	SCARD_ATTR_POWER_MGMT_SUPPORT: 'SCARD_ATTR_POWER_MGMT_SUPPORT',
	SCARD_ATTR_SUPRESS_T1_IFS_REQUEST: 'SCARD_ATTR_SUPRESS_T1_IFS_REQUEST',
	SCARD_ATTR_USER_AUTH_INPUT_DEVICE: 'SCARD_ATTR_USER_AUTH_INPUT_DEVICE',
	SCARD_ATTR_USER_TO_CARD_AUTH_DEVICE:
		'SCARD_ATTR_USER_TO_CARD_AUTH_DEVICE',
	SCARD_ATTR_VENDOR_IFD_SERIAL_NO: 'SCARD_ATTR_VENDOR_IFD_SERIAL_NO',
	SCARD_ATTR_VENDOR_IFD_TYPE: 'SCARD_ATTR_VENDOR_IFD_TYPE',
	SCARD_ATTR_VENDOR_IFD_VERSION: 'SCARD_ATTR_VENDOR_IFD_VERSION',
	SCARD_ATTR_VENDOR_NAME: 'SCARD_ATTR_VENDOR_NAME',
}

BLOCK_NUMBER = 0x04
AUTHENTICATE = [0xFF, 0x88, 0x00, BLOCK_NUMBER, 0x60, 0x00]

COMMAND = [0xFF, 0xCA, 0x00, 0x00, 0x00]


SELECT = [0xA0, 0xA4, 0x00, 0x00, 0x02]

GET_UID = [0xFF,0xCA,0x00,0x00,0x04]

READ_BYTES = [0xFF,0xB0,0x00,0x04,0x04]
WRITE_BLOCKS = [0xFF,0xD6,0x00,0x04,0x04,0xFF,0xFF,0xFF,0xFF] # Data are the last three items in the list.


READ_16_BINARY_BLOCKS = [0xFF,0xB0,0x00,0x04,0x10] # Read 16 bytes from the binary block 0x04h.
READ_4_BINARY_BLOCKS = [0xFF,0xB0,0x00,0x04,0x04] # Read 4 bytes from the binary block 0x04h.


NUMBER_BYTES_TO_UPDATE = 0x10
UPDATE_BLOCKS = [0xFF, 0xD6, 0x00, BLOCK_NUMBER, NUMBER_BYTES_TO_UPDATE, 0x00, 0x01, 0x02, 0x03, 0x04, 0x05, 0x06, 0x07, 0x08, 0x09, 0x0A, 0x0B, 0x0C, 0x0D, 0x0E, 0x0F]


UPDATE_FIXED_BLOCKS = [0xFF, 0xD6, 0x00, BLOCK_NUMBER, NUMBER_BYTES_TO_UPDATE]


UPDATE_BLOCKS_WITH_DATA = [0xFF, 0xD6, 0x00, BLOCK_NUMBER]
READ_BLOCKS_RECENTLY_UPDATED = [0xFF,0xB0,0x00,BLOCK_NUMBER]


class NFC_Reader():
	def __init__(self):
		self.hcontext = None
		self.readers = []
		self.reader = None
		self.hcard = None
		self.dwActiveProtocol = None
		self.data_blocks = []
		
		try:
			self.hresult, self.hcontext = SCardEstablishContext(SCARD_SCOPE_USER)
			if self.hresult != SCARD_S_SUCCESS:
				print(f"Failed to establish context: {SCardGetErrorMessage(self.hresult)}")
				return

			self.hresult, self.readers = SCardListReaders(self.hcontext, [])
			if self.hresult != SCARD_S_SUCCESS or len(self.readers) == 0:
				print("No NFC readers found.")
				return

			self.reader = self.readers[0]
			if VERBOSE:
				print("Found reader: " +  str(self.reader))
		except Exception as e:
			print(f"Error initializing NFC Reader: {e}")

	def is_ready(self):
		return self.reader is not None

	@property
	def reader_name(self):
		return str(self.reader) if self.reader else "No Reader"

	def connect(self):
		"""Attempt to connect to a card if present."""
		if not self.reader:
			return False
		
		# If already connected, disconnect first to ensure fresh state
		if self.hcard:
			try:
				SCardDisconnect(self.hcard, SCARD_LEAVE_CARD)
			except:
				pass
			self.hcard = None

		try:
			self.hresult, self.hcard, self.dwActiveProtocol = SCardConnect(
					self.hcontext,
					self.reader,
					SCARD_SHARE_SHARED,
					SCARD_PROTOCOL_T0 | SCARD_PROTOCOL_T1)
			return self.hresult == SCARD_S_SUCCESS
		except:
			return False

	def get_card_status(self):
		if not self.hcard:
			if not self.connect():
				return None

		hresult, reader, state, protocol, atr = SCardStatus(self.hcard)
		if hresult != SCARD_S_SUCCESS:
			return None
		
		converted = toHexString(atr)
		return converted

	def read_uid(self):
		"""Attempts to connect and read UID. Returns None if no card is present."""
		if not self.connect():
			return None
		
		try:
			response, uid_hex = self.send_command(GET_UID)
			# Success code for ACR122U is [..., 0x90, 0x00] usually or check response length
			if response and len(response) >= 2 and response[-2:] == [0x90, 0x00]:
				# Return just the UID part (usually first 4-7 bytes depending on card)
				# But toHexString(response) will include the SW1 SW2 status bytes
				# The GET_UID command [0xFF, 0xCA, 0x00, 0x00, 0x00] returns UID + SW1 SW2
				return uid_hex
			elif response:
				# If we got a response but it's not the success code, still return what we have
				# as some cards might behave differently, or the user's original logic expected this.
				return uid_hex
			return None
		except:
			return None
		finally:
			# Disconnect after read to allow other processes or re-taps
			if self.hcard:
				try:
					SCardDisconnect(self.hcard, SCARD_LEAVE_CARD)
				except:
					pass
				self.hcard = None

	def send_command(self, command):
		if not self.hcard:
			if not self.connect():
				return [], ""
		
		try:
			self.hresult, self.response = SCardTransmit(self.hcard, self.dwActiveProtocol, command)
			value = toHexString(self.response)
			if VERBOSE:
				print("Value: " + value +  " , Response:  " + str(self.response) + " HResult: " + str(self.hresult))
			return self.response, value
		except Exception as e:
			if VERBOSE:
				print(f"Transmit error: {e}")
			return [], ""

	def write_data(self, string):
		if not self.connect():
			print("No card present for writing.")
			return

		int_array = list(map(ord, string))
		if(len(int_array) > 16):
			print("String too long (max 16 chars).")
			return

		# Prepare data
		data_to_write = list(UPDATE_FIXED_BLOCKS)
		data_to_write.extend(int_array)
		# Pad with zeros if less than 16
		data_to_write.extend([0x00] * (16 - len(int_array)))

		# Authenticate
		response, _ = self.send_command(AUTHENTICATE)
		if(response[-2:] == [0x90, 0x00] or response == [144, 0]):
			print("Authentication successful. Writing data...")
			self.send_command(data_to_write)
		else:
			print("Unable to authenticate.")	
		
		if self.hcard:
			SCardDisconnect(self.hcard, SCARD_LEAVE_CARD)
			self.hcard = None

	def read_data(self):
		if not self.connect():
			return None

		response, _ = self.send_command(AUTHENTICATE)
		if(response[-2:] == [0x90, 0x00] or response == [144, 0]):
			print("Authentication successful. Reading data...")
			result, value = self.send_command(READ_16_BINARY_BLOCKS)
			
			if self.hcard:
				SCardDisconnect(self.hcard, SCARD_LEAVE_CARD)
				self.hcard = None
			return result
		else:
			print("Unable to authenticate.")
			if self.hcard:
				SCardDisconnect(self.hcard, SCARD_LEAVE_CARD)
				self.hcard = None
			return None

if __name__ == '__main__':
	VERBOSE = True
	reader = NFC_Reader()
	if not reader.is_ready():
		print("Exiting...")
	else:
		print("Waiting for card scan (Press Ctrl+C to quit)...")
		try:
			while True:
				uid = reader.read_uid()
				if uid:
					print(f"Card Detected! UID: {uid}")
					time.sleep(2) # Pause after detection
				time.sleep(0.5)
		except KeyboardInterrupt:
			print("\nStopped.")
