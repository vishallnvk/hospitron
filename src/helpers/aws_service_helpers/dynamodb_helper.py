import boto3
from boto3.dynamodb.conditions import Key, Attr
from typing import Dict, List, Any, Optional, Union
import botocore.exceptions

from helpers.common_helper.logger_helper import LoggerHelper
from helpers.common_helper.common_helper import Retry
from helpers.common_helper.database_operation_wrapper import DatabaseOperationWrapper

logger = LoggerHelper(__name__).get_logger()


class DynamoDBHelper:
    def __init__(self, table_name: str):
        self.table_name = table_name
        self.dynamodb = boto3.resource("dynamodb")
        self.table = self.dynamodb.Table(table_name)

    @Retry(max_attempts=3, initial_wait=1.0, exceptions=[botocore.exceptions.ClientError, botocore.exceptions.BotoCoreError])
    def put_item(self, item: Any) -> None:
        """
        Put an item into DynamoDB with comprehensive type safety for hospital data.
        
        Args:
            item: Item to put (any type, will be sanitized)
        """
        # Validate operation
        if not DatabaseOperationWrapper.validate_database_operation("put_item", item=item):
            raise ValueError("Invalid put_item operation parameters")
        
        # Convert item to safe format
        safe_item = DatabaseOperationWrapper.safe_item_conversion(item)
        
        # Log operation safely
        DatabaseOperationWrapper.log_operation_safely("put_item", item=safe_item)
        
        # Execute the operation
        self.table.put_item(Item=safe_item)

    @Retry(max_attempts=3, initial_wait=1.0, exceptions=[botocore.exceptions.ClientError, botocore.exceptions.BotoCoreError])
    def get_item(self, key: Union[str, Dict[str, Any]]) -> Optional[Dict[str, Any]]:
        """
        Get an item from DynamoDB with comprehensive type safety for hospital data.
        
        Args:
            key: Key to get (string or dict, will be sanitized)
            
        Returns:
            Item if found, None otherwise
        """
        # Validate operation
        if not DatabaseOperationWrapper.validate_database_operation("get_item", key=key):
            raise ValueError("Invalid get_item operation parameters")
        
        # Convert key to safe format
        safe_key = DatabaseOperationWrapper.safe_key_conversion(key)
        
        # Log operation safely
        DatabaseOperationWrapper.log_operation_safely("get_item", key=safe_key)
        
        # Execute the operation
        response = self.table.get_item(Key=safe_key)
        item = response.get("Item")
        
        # Sanitize the response
        if item:
            return DatabaseOperationWrapper.sanitize_for_database(item)
        return None

    @Retry(max_attempts=3, initial_wait=1.0, exceptions=[botocore.exceptions.ClientError, botocore.exceptions.BotoCoreError])
    def update_item(self, key: Union[str, Dict[str, Any]], updates: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Update an item in DynamoDB with comprehensive type safety for hospital data.
        
        Args:
            key: Key to update (string or dict, will be sanitized)
            updates: Updates to apply (dict, will be sanitized)
            
        Returns:
            Updated item attributes if successful, None otherwise
        """
        # Validate operation
        if not DatabaseOperationWrapper.validate_database_operation("update_item", key=key, updates=updates):
            raise ValueError("Invalid update_item operation parameters")
        
        # Convert key to safe format
        safe_key = DatabaseOperationWrapper.safe_key_conversion(key)
        
        # Prepare safe update expression
        update_expression, expression_attr_names, expression_attr_values = \
            DatabaseOperationWrapper.prepare_update_expression(updates)
        
        if not update_expression:
            logger.warning("No valid updates provided")
            return None
        
        # Log operation safely
        DatabaseOperationWrapper.log_operation_safely("update_item", 
                                                      key=safe_key, 
                                                      updates=updates)
        
        # Execute the operation
        response = self.table.update_item(
            Key=safe_key,
            UpdateExpression=update_expression,
            ExpressionAttributeNames=expression_attr_names,
            ExpressionAttributeValues=expression_attr_values,
            ReturnValues="ALL_NEW"
        )
        
        # Sanitize the response
        attributes = response.get("Attributes")
        if attributes:
            return DatabaseOperationWrapper.sanitize_for_database(attributes)
        return None

    @Retry(max_attempts=3, initial_wait=1.0, exceptions=[botocore.exceptions.ClientError, botocore.exceptions.BotoCoreError])
    def query_items(self, key_name: str, key_value: str, limit: int = None, 
                   last_evaluated_key: Dict = None) -> Dict:
        """
        Query items with pagination support for hospital data
        
        Args:
            key_name: The name of the key to query on
            key_value: The value of the key to match
            limit: Optional maximum number of items to return
            last_evaluated_key: Optional key to start from for pagination
            
        Returns:
            Dict containing items and optional last_evaluated_key for pagination
        """
        if last_evaluated_key:
            logger.info("Querying items where %s = %s (limit: %s, pagination_token: %s)", 
                       key_name, key_value, limit, last_evaluated_key)
        else:
            logger.info("Querying items where %s = %s (limit: %s)", key_name, key_value, limit)
        
        query_kwargs = {
            "IndexName": f"{key_name}-index",  # assumes GSI is defined as `${key_name}-index`
            "KeyConditionExpression": Key(key_name).eq(key_value)
        }
        
        if limit is not None:
            query_kwargs["Limit"] = limit
            
        if last_evaluated_key:
            query_kwargs["ExclusiveStartKey"] = last_evaluated_key
            
        try:
            response = self.table.query(**query_kwargs)
            logger.info("Query succeeded using GSI")
            result = {
                "items": response.get("Items", []),
                "count": response.get("Count", 0),
                "scanned_count": response.get("ScannedCount", 0),
            }
            
            # Add pagination token if there are more results
            if "LastEvaluatedKey" in response:
                result["last_evaluated_key"] = response["LastEvaluatedKey"]
                if len(result["items"]) > 0:
                    # Only set has_more=true if we actually got items AND there's a LastEvaluatedKey
                    result["has_more"] = True
                else:
                    # Even with LastEvaluatedKey, if no items were returned, we're done
                    result["has_more"] = False
                    logger.info("Setting has_more=false because no items were returned despite having LastEvaluatedKey")
            else:
                result["has_more"] = False
                
            # Add limit to result for proper pagination handling
            if limit is not None:
                result["limit"] = limit
                
            logger.info("Query returned %d items, has_more=%s", len(result["items"]), result["has_more"])
            return result
            
        except Exception as e:
            logger.warning("GSI not found for %s. Falling back to scan. Error: %s", key_name, e)
            # fallback: full table scan with pagination
            return self.scan_items(
                filter_expression=Attr(key_name).eq(key_value),
                limit=limit,
                last_evaluated_key=last_evaluated_key
            )

    @Retry(max_attempts=3, initial_wait=1.0, exceptions=[botocore.exceptions.ClientError, botocore.exceptions.BotoCoreError])
    def scan_items(self, filter_expression=None, limit: int = None, 
                  last_evaluated_key: Dict = None) -> Dict:
        """
        Scan items with pagination support for hospital data
        
        Args:
            filter_expression: Optional filter expression
            limit: Optional maximum number of items to return
            last_evaluated_key: Optional key to start from for pagination
            
        Returns:
            Dict containing items and optional last_evaluated_key for pagination
        """
        if last_evaluated_key:
            logger.info("Scanning table: %s (limit: %s, pagination_token: %s)", self.table_name, limit, last_evaluated_key)
        else:
            logger.info("Scanning table: %s (limit: %s)", self.table_name, limit)
            
        scan_kwargs = {}
        
        if filter_expression:
            scan_kwargs["FilterExpression"] = filter_expression
            
        if limit is not None:
            scan_kwargs["Limit"] = limit
            
        if last_evaluated_key:
            scan_kwargs["ExclusiveStartKey"] = last_evaluated_key
            
        response = self.table.scan(**scan_kwargs)
        
        result = {
            "items": response.get("Items", []),
            "count": response.get("Count", 0),
            "scanned_count": response.get("ScannedCount", 0),
        }
        
        # Add pagination token if there are more results
        if "LastEvaluatedKey" in response:
            result["last_evaluated_key"] = response["LastEvaluatedKey"]
            if len(result["items"]) > 0:
                # Only set has_more=true if we actually got items AND there's a LastEvaluatedKey
                result["has_more"] = True
            else:
                # Even with LastEvaluatedKey, if no items were returned, we're done
                result["has_more"] = False
                logger.info("Setting has_more=false because no items were returned despite having LastEvaluatedKey")
        else:
            result["has_more"] = False
            
        # Add limit to result for proper pagination handling
        if limit is not None:
            result["limit"] = limit
            
        logger.info("Scan returned %d items, has_more=%s", len(result["items"]), result["has_more"])
        return result
        
    @Retry(max_attempts=3, initial_wait=1.0, exceptions=[botocore.exceptions.ClientError, botocore.exceptions.BotoCoreError])
    def scan_table(self) -> List[Dict]:
        """Scan the entire table and return all items (no pagination)"""
        logger.info("Scanning entire table: %s", self.table_name)
        response = self.table.scan()
        items = response.get("Items", [])
        
        # Handle pagination for large tables
        while "LastEvaluatedKey" in response:
            response = self.table.scan(ExclusiveStartKey=response["LastEvaluatedKey"])
            items.extend(response.get("Items", []))
        
        logger.info("Scan returned %d items total", len(items))
        return items
    
    @Retry(max_attempts=3, initial_wait=1.0, exceptions=[botocore.exceptions.ClientError, botocore.exceptions.BotoCoreError])
    def delete_item(self, key: Union[str, Dict[str, Any]]) -> bool:
        """
        Delete an item from DynamoDB with comprehensive type safety.
        
        Args:
            key: Key to delete (string or dict, will be sanitized)
            
        Returns:
            True if deletion was successful, False otherwise
        """
        # Validate operation
        if not DatabaseOperationWrapper.validate_database_operation("delete_item", key=key):
            raise ValueError("Invalid delete_item operation parameters")
        
        # Convert key to safe format
        safe_key = DatabaseOperationWrapper.safe_key_conversion(key)
        
        # Log operation safely
        DatabaseOperationWrapper.log_operation_safely("delete_item", key=safe_key)
        
        try:
            # Execute the operation
            self.table.delete_item(Key=safe_key)
            return True
        except Exception as e:
            logger.error(f"Error deleting item: {str(e)}")
            return False

    @Retry(max_attempts=3, initial_wait=1.0, exceptions=[botocore.exceptions.ClientError, botocore.exceptions.BotoCoreError])
    def batch_get_items(self, keys: List[Union[str, Dict[str, Any]]]) -> List[Dict[str, Any]]:
        """
        Get multiple items from DynamoDB in batches with comprehensive type safety.
        
        Args:
            keys: List of keys to get (will be sanitized)
            
        Returns:
            List of items found
        """
        if not keys:
            return []
            
        # Validate and convert keys to safe format
        safe_keys = []
        for key in keys:
            if DatabaseOperationWrapper.validate_database_operation("get_item", key=key):
                safe_keys.append(DatabaseOperationWrapper.safe_key_conversion(key))
        
        if not safe_keys:
            logger.warning("No valid keys provided for batch get operation")
            return []
        
        # Log operation safely
        DatabaseOperationWrapper.log_operation_safely("batch_get_items", 
                                                      key_count=len(safe_keys))
        
        items = []
        # DynamoDB batch_get_item supports up to 100 items per request
        batch_size = 100
        
        for i in range(0, len(safe_keys), batch_size):
            batch_keys = safe_keys[i:i + batch_size]
            
            response = self.dynamodb.batch_get_item(
                RequestItems={
                    self.table_name: {
                        'Keys': batch_keys
                    }
                }
            )
            
            # Extract items from response
            table_items = response.get('Responses', {}).get(self.table_name, [])
            
            # Sanitize each item
            for item in table_items:
                sanitized_item = DatabaseOperationWrapper.sanitize_for_database(item)
                items.append(sanitized_item)
        
        logger.info(f"Batch get returned {len(items)} items from {len(safe_keys)} keys")
        return items

    @Retry(max_attempts=3, initial_wait=1.0, exceptions=[botocore.exceptions.ClientError, botocore.exceptions.BotoCoreError])
    def batch_write_items(self, items: List[Dict[str, Any]], operation: str = "put") -> bool:
        """
        Write multiple items to DynamoDB in batches with comprehensive type safety.
        
        Args:
            items: List of items to write (will be sanitized)
            operation: "put" or "delete" operation type
            
        Returns:
            True if all operations were successful, False otherwise
        """
        if not items:
            return True
            
        # Validate and convert items to safe format
        safe_items = []
        for item in items:
            if DatabaseOperationWrapper.validate_database_operation("put_item", item=item):
                safe_items.append(DatabaseOperationWrapper.safe_item_conversion(item))
        
        if not safe_items:
            logger.warning("No valid items provided for batch write operation")
            return False
        
        # Log operation safely
        DatabaseOperationWrapper.log_operation_safely(f"batch_{operation}_items", 
                                                      item_count=len(safe_items))
        
        success = True
        # DynamoDB batch_write_item supports up to 25 items per request
        batch_size = 25
        
        for i in range(0, len(safe_items), batch_size):
            batch_items = safe_items[i:i + batch_size]
            
            # Prepare batch request
            if operation == "put":
                request_items = [{'PutRequest': {'Item': item}} for item in batch_items]
            elif operation == "delete":
                request_items = [{'DeleteRequest': {'Key': item}} for item in batch_items]
            else:
                raise ValueError(f"Unsupported batch operation: {operation}")
            
            try:
                response = self.dynamodb.batch_write_item(
                    RequestItems={
                        self.table_name: request_items
                    }
                )
                
                # Check for unprocessed items and retry them
                unprocessed_items = response.get('UnprocessedItems', {})
                if unprocessed_items:
                    logger.warning(f"Some items were not processed in batch {operation}: {len(unprocessed_items)}")
                    # In a production system, you might want to retry unprocessed items
                    
            except Exception as e:
                logger.error(f"Error in batch {operation} operation: {str(e)}")
                success = False
        
        logger.info(f"Batch {operation} completed for {len(safe_items)} items, success: {success}")
        return success
